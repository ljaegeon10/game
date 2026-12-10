"""Nest Deck — Google Nest Hub as a Stream Deck for a Windows PC.

    python nestdeck.py              run the server (and keep the panel on the hub)
    python nestdeck.py --add PATH   add app buttons (used by add_app.bat)
"""

from __future__ import annotations

import argparse
import copy
import json
import mimetypes
import os
import secrets
import socket
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import nowplaying
import obs as obs_mod
import plugins
import sysmon
import weather as weather_mod
import winctl

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
CONFIG_PATH = HERE / "config.json"
EXAMPLE_PATH = HERE / "config.example.json"
MEDIA = HERE / "media"

try:
    import pychromecast
    from pychromecast.config import APP_DASHCAST
    from pychromecast.controllers.dashcast import DashCastController
except Exception:  # not installed: the panel still works from a phone/browser
    pychromecast = None


def log(*parts) -> None:
    print(time.strftime("[%H:%M:%S]"), *parts, flush=True)


THEMES = ["studio", "oled", "midnight", "neon", "sunset", "forest", "paper"]

# look of the hub (all editable in the editor's 꾸미기 window)
DEFAULTS = {
    "theme": {"preset": "studio", "accent": "", "bg": "", "bg_image": "", "bg_dim": 45, "plate": True,
              "key_style": "glass", "key_shape": 16, "labels": "normal", "gap": 20, "icon_size": 100,
              "press_fx": True},
    "header": {"show": True, "clock": True, "seconds": False, "date": True, "weather": True, "air": False,
               "metrics": [], "nowplaying": False, "status": True},
    "home": {"enabled": True, "idle_min": 5, "layout": "dashboard", "clock_style": "digital",
             "seconds": False, "widgets": ["weather", "forecast", "air", "nowplaying", "system"],
             "metrics": ["cpu", "ram", "gpu"], "dday_label": "", "dday_date": "", "note": "",
             "photos": [], "photo_sec": 30, "night": False, "night_from": "23:00", "night_to": "07:00",
             "night_level": 60},
    "weather": dict(weather_mod.DEFAULT),
}


# ----------------------------------------------------------------------------
# config (the file is the source of truth; re-read when it changes on disk)
# ----------------------------------------------------------------------------
class Config:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.lock = threading.RLock()
        self._data: dict | None = None
        self._mtime = None

    @staticmethod
    def normalize(cfg: dict) -> dict:
        cfg.setdefault("port", 8790)
        cfg.setdefault("hub_name", "")
        cfg.setdefault("auto_cast", True)
        cfg.setdefault("pc_ip", "")
        cfg["columns"] = max(2, min(8, int(cfg.get("columns", 5))))
        cfg["rows"] = max(1, min(6, int(cfg.get("rows", 3))))
        if not cfg.get("token"):
            cfg["token"] = secrets.token_urlsafe(9)
        o = cfg.setdefault("obs", {})
        o.setdefault("enabled", True)
        o.setdefault("host", "localhost")
        o.setdefault("port", 4455)
        o.setdefault("password", "")
        cfg.setdefault("h24", True)
        for key, defaults in DEFAULTS.items():
            sect = cfg.get(key)
            if not isinstance(sect, dict):
                sect = cfg[key] = {}
            for k, v in defaults.items():
                sect.setdefault(k, copy.deepcopy(v))
        if cfg["theme"].get("preset") not in THEMES:
            cfg["theme"]["preset"] = "studio"
        pages = cfg.get("pages") or [{"name": "메인", "buttons": []}]
        size = cfg["columns"] * cfg["rows"]
        seen_ids = set()
        for i, page in enumerate(pages):
            page.setdefault("name", f"페이지 {i + 1}")
            if not page.get("id") or page["id"] in seen_ids:
                page["id"] = secrets.token_hex(3)
            seen_ids.add(page["id"])
            page["folder"] = bool(page.get("folder"))
            page.setdefault("auto_app", "")
            buttons = list(page.get("buttons") or [])
            buttons = [b if isinstance(b, dict) and b.get("action") else None for b in buttons]
            # keep buttons past the grid size instead of dropping them silently
            while len(buttons) > size and buttons[-1] is None:
                buttons.pop()
            buttons += [None] * (size - len(buttons))
            page["buttons"] = buttons
        cfg["pages"] = pages
        return cfg

    def get(self) -> dict:
        with self.lock:
            if not self.path.exists():
                self.path.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            mtime = self.path.stat().st_mtime_ns
            if self._data is None or mtime != self._mtime:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                had_token = bool(raw.get("token"))
                self._data = self.normalize(raw)
                self._mtime = mtime
                if not had_token:
                    self.save(self._data)
            return self._data

    def save(self, cfg: dict) -> dict:
        with self.lock:
            cfg = self.normalize(copy.deepcopy(cfg))
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
            self._data = cfg
            self._mtime = self.path.stat().st_mtime_ns
            return cfg

    @property
    def rev(self) -> int:
        self.get()
        return (self._mtime or 0) // 1000  # microseconds: stays exact in JavaScript


CONFIG = Config(CONFIG_PATH)
COM = winctl.ComWorker()
AUDIO = COM.call(winctl.make_audio)


# ----------------------------------------------------------------------------
# keeping the panel on the Nest Hub
# ----------------------------------------------------------------------------
# two zeroconf discoveries at once (auto-connect + the editor's "찾기") can stall
DISCOVERY_LOCK = threading.Lock()


class HubCaster:
    INTERVAL = 15  # seconds between checks

    def __init__(self) -> None:
        self.cast = None
        self.browser = None
        self.dash = None
        self.name = None
        self.status = "꺼짐" if pychromecast is None else "시작하는 중"
        self.paused_until = 0.0
        self.force = False
        self.wanted: str | None = None
        self.away_until = 0.0
        self.wake = threading.Event()
        self.lock = threading.Lock()

    def start(self) -> None:
        if pychromecast is None:
            log("pychromecast 가 없어 허브 캐스트를 건너뜁니다 (pip install -r requirements.txt)")
            return
        threading.Thread(target=self._loop, name="hub-caster", daemon=True).start()

    # -- public ---------------------------------------------------------------
    def cast_now(self) -> None:
        self.paused_until = 0
        self.force = True
        self.wake.set()

    def pause(self, minutes: float) -> None:
        self.paused_until = time.time() + minutes * 60
        with self.lock:
            cast = self.cast
        if cast is not None and cast.app_id == APP_DASHCAST:
            try:
                cast.quit_app()
            except Exception:
                pass
        self.status = f"{int(minutes)}분 동안 숨김"
        self.wake.set()

    def show_url(self, url: str, minutes: float) -> None:
        """Put a web page on the whole hub screen, then come back to the deck."""
        with self.lock:
            cast, dash = self.cast, self.dash
        if cast is None or dash is None:
            raise RuntimeError("허브에 연결되어 있지 않습니다")
        self.away_until = time.time() + max(1.0, minutes) * 60
        dash.load_url(url, force=True)
        self.status = "웹페이지 표시 중"

    def info(self) -> dict:
        return {"name": self.name, "status": self.status,
                "paused": self.paused_until > time.time()}

    @staticmethod
    def discover(timeout: float = 6) -> list[dict]:
        if pychromecast is None:
            return []
        with DISCOVERY_LOCK:
            casts, browser = pychromecast.get_chromecasts(timeout=timeout)
        try:
            return [{"name": c.cast_info.friendly_name, "model": c.cast_info.model_name,
                     "host": c.cast_info.host} for c in casts]
        finally:
            browser.stop_discovery()

    # -- internals ------------------------------------------------------------
    def _drop(self) -> None:
        with self.lock:
            cast, browser = self.cast, self.browser
            self.cast = self.browser = self.dash = None
        for fn in (lambda: cast and cast.disconnect(timeout=3),
                   lambda: browser and browser.stop_discovery()):
            try:
                fn()
            except Exception:
                pass

    def _connect(self, wanted: str) -> None:
        self._drop()
        self.status = "허브 찾는 중"
        with DISCOVERY_LOCK:
            if wanted:
                casts, browser = pychromecast.get_listed_chromecasts(
                    friendly_names=[wanted], discovery_timeout=10)
            else:
                casts, browser = pychromecast.get_chromecasts(timeout=10)
            hubs = [c for c in casts if "hub" in (c.cast_info.model_name or "").lower()]
            casts = hubs[:1]
        if not casts:
            browser.stop_discovery()
            self.status = (f"'{wanted}' 을(를) 찾지 못함" if wanted
                           else "네스트 허브를 찾지 못함")
            return
        cast = casts[0]
        cast.wait(timeout=15)
        dash = DashCastController()
        cast.register_handler(dash)
        with self.lock:
            self.cast, self.browser, self.dash = cast, browser, dash
        self.name = cast.cast_info.friendly_name
        self.wanted = wanted
        self.status = "연결됨"
        log(f"허브 연결: {cast.cast_info.friendly_name} ({cast.cast_info.model_name}, "
            f"{cast.cast_info.host})")

    def panel_url(self, cfg: dict) -> str:
        ip = cfg.get("pc_ip") or ""
        if not ip:
            target = self.cast.cast_info.host if self.cast else "8.8.8.8"
            ip = local_ip(target)
        return f"http://{ip}:{cfg['port']}/?k={cfg['token']}"

    def _tick(self) -> None:
        cfg = CONFIG.get()
        if not cfg.get("auto_cast", True):
            self.status = "자동 캐스트 꺼짐"
            return
        if self.paused_until > time.time():
            return
        wanted = cfg.get("hub_name", "").strip()
        if self.cast is None or wanted != self.wanted:
            self._connect(wanted)
            if self.cast is None:
                return
        cast = self.cast
        if not cast.socket_client.is_connected:
            self.status = "허브 재연결 중"
            return
        app = cast.app_id
        if self.away_until:
            if app == APP_DASHCAST and time.time() < self.away_until:
                self.status = "웹페이지 표시 중 (시간이 지나면 덱으로 돌아옴)"
                return
            # time is up (or the page was closed with "Hey Google, stop")
            self.away_until = 0
            if app == APP_DASHCAST:
                self.force = True
        if app == APP_DASHCAST and not self.force:
            self.status = "패널 표시 중"
            return
        if app == APP_DASHCAST or cast.is_idle or self.force:
            url = self.panel_url(cfg)
            log(f"허브에 패널 띄우기 → {url}")
            self.dash.load_url(url, force=True)
            self.force = False
            self.status = "패널 표시 중"
        else:
            name = cast.status.display_name if cast.status else app
            self.status = f"다른 앱 사용 중 ({name}) — 끝나면 다시 띄움"

    def _loop(self) -> None:
        backoff = self.INTERVAL
        while True:
            try:
                self._tick()
                backoff = self.INTERVAL
            except Exception as exc:
                log("허브 캐스트 오류:", exc)
                self.status = f"오류: {exc}"
                self._drop()
                backoff = min(backoff * 2, 120)
            self.wake.wait(backoff)
            self.wake.clear()


HUB = HubCaster()


def local_ip(toward: str = "8.8.8.8") -> str:
    """The PC's address on the network that reaches `toward` (no packet is sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((toward, 9))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# ----------------------------------------------------------------------------
# OBS, installed apps, the app in front
# ----------------------------------------------------------------------------
_watch_cache: dict = {"rev": None, "value": (set(), set())}


def _obs_watch():
    """Which OBS inputs / sources the buttons show state for."""
    rev = CONFIG.rev
    if _watch_cache["rev"] != rev:
        inputs, items = set(), set()
        for page in CONFIG.get()["pages"]:
            for b in page["buttons"]:
                a = (b or {}).get("action") or {}
                if a.get("type") == "obs" and a.get("op") == "mute" and a.get("input"):
                    inputs.add(a["input"])
                if a.get("type") == "obs" and a.get("op") == "source" and a.get("item"):
                    items.add(a["item"])
        _watch_cache.update(rev=rev, value=(inputs, items))
    return _watch_cache["value"]


OBS = obs_mod.OBS(lambda: CONFIG.get().get("obs", {}), _obs_watch)
LIB = plugins.Library()
SYS = sysmon.SysMon()
FG = {"exe": ""}
WEATHER = weather_mod.Weather(lambda: CONFIG.get().get("weather", {}))
NP = nowplaying.NowPlaying()


class Timers:
    """Timer / stopwatch keys. Kept on the PC so they survive the hub reloading the panel."""

    def __init__(self) -> None:
        self.t: dict[str, dict] = {}
        self.lock = threading.Lock()

    @staticmethod
    def _elapsed(t: dict) -> float:
        return t["acc"] + (time.time() - t["since"] if t["running"] else 0.0)

    def press(self, key: str, action: dict, phase: str) -> None:
        kind = action["type"]
        dur = 0.0
        if kind == "timer":
            dur = float(action.get("minutes", 5) or 0) * 60 + float(action.get("seconds", 0) or 0)
            if dur <= 0:
                raise ValueError("타이머 시간을 정해 주세요")
        with self.lock:
            t = self.t.get(key)
            if t is None or t["kind"] != kind or (t["dur"] != dur and not t["running"]):
                t = self.t[key] = {"kind": kind, "running": False, "since": 0.0, "acc": 0.0, "dur": dur,
                                   "done": False}
            t["dur"] = dur
            if phase == "long" or t["done"]:
                t.update(running=False, acc=0.0, done=False)       # long press / after the alarm: reset
            elif t["running"]:
                t.update(running=False, acc=self._elapsed(t))      # pause
            else:
                t.update(running=True, since=time.time())          # start / resume

    def snapshot(self) -> dict:
        out = {}
        with self.lock:
            for key, t in self.t.items():
                e = self._elapsed(t)
                if t["kind"] == "timer" and t["running"] and e >= t["dur"]:
                    t.update(running=False, acc=t["dur"], done=True)
                    e = t["dur"]
                    log("타이머 끝:", key)
                out[key] = {"kind": t["kind"], "running": t["running"], "elapsed": round(e, 2),
                            "dur": t["dur"], "done": t["done"]}
        return out


TIMERS = Timers()


def _track_foreground() -> None:
    while True:
        try:
            FG["exe"] = winctl.foreground_exe()
        except Exception:
            pass
        time.sleep(0.7)


# ----------------------------------------------------------------------------
# actions
# ----------------------------------------------------------------------------
_running_macros: set = set()


def _run_macro(steps: list, key: str) -> None:
    try:
        for step in steps:
            a = step if isinstance(step, dict) else {}
            if a.get("type") == "delay":
                time.sleep(max(0, min(600_000, float(a.get("ms", 0) or 0))) / 1000)
            elif a.get("type") in ("multi", "folder", "page"):
                continue  # not inside a macro
            else:
                run_action(a)
                time.sleep(0.05)
    except Exception as exc:
        log("매크로 중단:", exc)
    finally:
        _running_macros.discard(key)


def run_action(action: dict, phase: str = "tap", key: str = "test") -> None:
    kind = action.get("type")
    if kind in ("timer", "stopwatch"):
        if phase in ("tap", "long"):
            TIMERS.press(key, action, phase)
        return
    if kind == "hotkey":
        keys, focus = action.get("keys", ""), action.get("focus", "")
        if action.get("hold") and phase == "down":
            if focus:
                winctl.focus_app(focus)
            winctl.keys_down(keys)
        elif action.get("hold") and phase == "up":
            winctl.keys_up(keys)
        elif phase != "up":
            if focus:
                winctl.send_to_app(keys, focus, restore=action.get("restore", True) is not False)
            else:
                winctl.send_combo(keys)
        return
    if phase == "up":
        return
    if kind == "mic_toggle":
        COM.call(AUDIO.mic_toggle)
    elif kind == "mic_mute":
        COM.call(AUDIO.mic_set, True)
    elif kind == "mic_unmute":
        COM.call(AUDIO.mic_set, False)
    elif kind == "volume":
        if "set" in action and action["set"] not in ("", None):
            COM.call(AUDIO.volume_set, float(action["set"]))
        else:
            COM.call(AUDIO.volume_step, float(action.get("step", 5)))
    elif kind == "mute_toggle":
        COM.call(AUDIO.mute_toggle)
    elif kind == "media":
        key = winctl.MEDIA_KEYS.get(action.get("key", "play_pause"), "playpause")
        winctl.send_combo(key)
    elif kind == "open":
        winctl.open_target(action.get("target", ""), action.get("args", ""))
    elif kind == "text":
        winctl.type_text(action.get("text", ""))
        if action.get("enter"):
            winctl.send_combo("enter")
    elif kind == "command":
        winctl.run_command(action.get("command", ""), bool(action.get("show")))
    elif kind == "system":
        winctl.system(action.get("op", ""))
    elif kind == "focus":
        winctl.focus_app(action.get("focus", ""))
    elif kind == "discord_channel":
        link = (action.get("link") or "").strip()
        if "/channels/" not in link:
            raise ValueError("디스코드 채널 링크를 넣어 주세요")
        winctl.open_target("discord://-/channels/" + link.split("/channels/", 1)[1])
    elif kind == "obs":
        OBS.run(action)
    elif kind == "multi":
        steps = action.get("steps") or []
        if not steps:
            raise ValueError("매크로에 단계가 없습니다")
        key = json.dumps(steps, sort_keys=True, ensure_ascii=False)
        if key in _running_macros:
            return  # already running: a second tap doesn't start it twice
        _running_macros.add(key)
        threading.Thread(target=_run_macro, args=(steps, key), daemon=True).start()
    elif kind == "delay":
        pass  # only means something inside a macro
    elif kind == "pause_cast":
        HUB.pause(float(action.get("minutes", 30)))
    elif kind == "hub_web":
        url = (action.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            raise ValueError("http:// 나 https:// 로 시작하는 주소를 넣어 주세요")
        if action.get("mode") == "full":
            import re
            m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/)|youtu\.be/)([\w-]{11})", url)
            lst = re.search(r"[?&]list=([\w-]+)", url) if "youtu" in url else None
            if m:
                url = f"https://www.youtube.com/embed/{m.group(1)}?autoplay=1" + (f"&list={lst.group(1)}" if lst else "")
            elif lst:
                url = f"https://www.youtube.com/embed/videoseries?list={lst.group(1)}&autoplay=1"
            HUB.show_url(url, float(action.get("minutes", 30) or 30))
        # "overlay" mode is shown by the panel itself
    elif kind == "monitor":
        if action.get("press") == "taskmgr":
            winctl.send_combo("ctrl+shift+esc")
        # "overlay": the panel opens its big monitor view
    elif kind == "nowplaying":
        press = action.get("press", "play_pause")
        if press in ("play_pause", "next", "prev"):
            music(press)
        # "overlay": the panel opens its big player
    elif kind == "music":
        music(action.get("op", "play_pause"), action.get("value"))
    elif kind == "music_open":
        target = (action.get("target") or "").strip()
        if not target:
            raise ValueError("열 주소를 넣어 주세요 (예: spotify:playlist:..., 멜론·유튜브 뮤직 주소)")
        winctl.open_target(target)
        wait = float(action.get("play_after", 0) or 0)
        if wait > 0:
            def later(w=min(wait, 30)):
                time.sleep(w)
                try:
                    NP.control("play")
                except Exception as exc:
                    log("재생 실패:", exc)
            threading.Thread(target=later, daemon=True).start()
    elif kind == "audio_device":
        audio_switch(action)
    elif kind == "theme":
        set_theme(action.get("preset", "next"))
    elif kind in ("page", "folder", "home", "clock", "calendar", "dday", "note", "weather"):
        pass  # shown / handled by the panel
    else:
        raise ValueError(f"모르는 동작: {kind}")


_DEVS = {"at": 0.0, "data": None}
_DEVS_LOCK = threading.Lock()


def audio_devices(max_age: float = 2.0) -> dict:
    """Output / input devices and which are default; read at most every couple of seconds."""
    with _DEVS_LOCK:
        if _DEVS["data"] is None or time.time() - _DEVS["at"] > max_age:
            try:
                _DEVS["data"] = COM.call(AUDIO.devices, timeout=5)
            except Exception as exc:
                _DEVS["data"] = {"out": [], "in": [], "error": str(exc)}
            _DEVS["at"] = time.time()
        return _DEVS["data"]


def _find_device(devs: dict, flow: str, dev_id: str, name: str = ""):
    items = devs.get(flow, [])
    hit = next((d for d in items if d["id"] == dev_id), None) if dev_id else None
    if hit is None and name:  # the id can change (e.g. driver reinstall); the name usually doesn't
        hit = next((d for d in items if d["name"] == name), None)
    return hit


def _guess_device(devs: dict, flow: str, kind: str, avoid: str = ""):
    items = [d for d in devs.get(flow, []) if d["id"] != avoid]
    return (next((d for d in items if d["kind"] == kind and d["connected"]), None)
            or next((d for d in items if d["kind"] == kind), None))


def switch_device(flow: str, dev: dict, comms: bool = True) -> None:
    what = "출력 장치" if flow == "out" else "마이크"
    if not dev:
        raise ValueError(f"바꿀 {what}를 골라 주세요")
    if not dev.get("connected"):
        raise ValueError(f"'{dev['short']}' 장치가 연결되어 있지 않아요")
    COM.call(AUDIO.set_default, dev["id"], bool(comms))
    _DEVS["at"] = 0.0  # read again on the next state
    log(f"{what}:", dev["name"])


def audio_switch(action: dict) -> None:
    flow = "in" if action.get("flow") == "in" else "out"
    mode = action.get("mode", "toggle")
    comms = action.get("comms", True) is not False
    devs = audio_devices(0)
    cur = devs.get("default_" + flow)
    if mode == "menu":
        return  # the panel shows the device list
    if mode == "set":
        dev = _find_device(devs, flow, action.get("device", ""), action.get("device_name", ""))
        switch_device(flow, dev, comms)
        mic = _find_device(devs, "in", action.get("mic", ""), action.get("mic_name", "")) if flow == "out" else None
        if mic and mic.get("connected"):
            switch_device("in", mic, comms)
        return
    if mode == "cycle":
        items = [d for d in devs.get(flow, []) if d["connected"]]
        if not items:
            raise ValueError("연결된 장치가 없어요")
        i = next((n for n, d in enumerate(items) if d["id"] == cur), -1)
        switch_device(flow, items[(i + 1) % len(items)], comms)
        return
    # toggle between "speaker" (a) and "earphone" (b)
    a = _find_device(devs, "out", action.get("a", ""), action.get("a_name", "")) or _guess_device(devs, "out", "speaker")
    b = (_find_device(devs, "out", action.get("b", ""), action.get("b_name", ""))
         or _guess_device(devs, "out", "headphones", avoid=(a or {}).get("id", "")))
    if not a or not b:
        raise ValueError("스피커와 이어폰으로 쓸 장치를 골라 주세요")
    to_b = cur != b["id"]
    dev, other = (b, a) if to_b else (a, b)
    if not dev.get("connected"):
        raise ValueError(f"'{action.get('b_label' if to_b else 'a_label') or dev['short']}' 장치가 연결되어 있지 않아요")
    switch_device("out", dev, comms)
    mic = _find_device(devs, "in", action.get("b_mic" if to_b else "a_mic", ""),
                       action.get("b_mic_name" if to_b else "a_mic_name", ""))
    if mic and mic.get("connected"):
        switch_device("in", mic, comms)


MUSIC_OPS = ("play_pause", "play", "pause", "next", "prev", "shuffle", "repeat", "seek", "skip")


def music(op: str, value=None) -> None:
    """Control whatever is playing: through Windows' media session when it can, media keys otherwise."""
    if op not in MUSIC_OPS:
        raise ValueError(f"모르는 음악 동작: {op}")
    if NP.control(op, value):
        return
    if op in ("play_pause", "play", "pause"):
        winctl.send_combo(winctl.MEDIA_KEYS["play_pause"])
    elif op in ("next", "prev"):
        winctl.send_combo(winctl.MEDIA_KEYS[op])
    else:
        raise ValueError("지금 재생 중인 앱이 이 기능을 지원하지 않아요")


def set_theme(preset: str) -> None:
    cfg = copy.deepcopy(CONFIG.get())
    cur = cfg["theme"].get("preset", "studio")
    if preset == "next":
        preset = THEMES[(THEMES.index(cur) + 1) % len(THEMES)] if cur in THEMES else THEMES[0]
    if preset not in THEMES:
        raise ValueError(f"모르는 테마: {preset}")
    cfg["theme"]["preset"] = preset
    CONFIG.save(cfg)


def find_button(cfg: dict, page_ref, index: int):
    pages = cfg["pages"]
    page = next((p for p in pages if p["id"] == page_ref), None)
    if page is None and str(page_ref).isdigit() and int(page_ref) < len(pages):
        page = pages[int(page_ref)]
    if page is None:
        return None
    buttons = page["buttons"]
    return buttons[index] if 0 <= index < len(buttons) else None


def current_state() -> dict:
    try:
        audio = COM.call(AUDIO.state, timeout=5)
    except Exception as exc:
        audio = {"volume": None, "muted": None, "mic_muted": None, "error": str(exc)}
    devs = audio_devices()
    for flow in ("out", "in"):
        d = _find_device(devs, flow, devs.get("default_" + flow) or "")
        audio["dev_" + flow] = {k: d[k] for k in ("id", "short", "kind")} if d else None
    return {**audio, "rev": CONFIG.rev, "hub": HUB.info(), "obs": OBS.state, "fg": FG["exe"],
            "sys": SYS.values, "weather_rev": WEATHER.rev, "np": NP.state, "timers": TIMERS.snapshot()}


def public_config(cfg: dict, local: bool) -> dict:
    out = {k: v for k, v in cfg.items() if k not in ("token", "obs") or local}
    if local:
        out["panel_url"] = HUB.panel_url(cfg)
        out["platform"] = sys.platform
    return out


def save_upload(body: dict) -> str:
    import base64
    import hashlib

    data = body.get("data", "")
    if "," in data:
        data = data.split(",", 1)[1]
    raw = base64.b64decode(data)
    if len(raw) > 8_000_000:
        raise ValueError("이미지가 너무 큽니다 (8MB 이하)")
    ext = Path(body.get("name", "icon.png")).suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"):
        raise ValueError("png, jpg, gif, webp, svg 이미지만 됩니다")
    MEDIA.mkdir(exist_ok=True)
    name = hashlib.sha1(raw).hexdigest()[:16] + ext
    (MEDIA / name).write_bytes(raw)
    return "/media/" + name


# ----------------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "NestDeck/1.0"

    def log_message(self, fmt, *args):  # quiet
        pass

    # -- helpers --------------------------------------------------------------
    @property
    def is_local(self) -> bool:
        return self.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def _query(self) -> dict:
        return {k: v[-1] for k, v in parse_qs(urlparse(self.path).query).items()}

    def _authorized(self) -> bool:
        if self.is_local:
            return True
        token = CONFIG.get()["token"]
        q = self._query()
        return secrets.compare_digest(q.get("k", "") or self.headers.get("X-Deck-Key", ""), token)

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, data, code: int = 200) -> None:
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _file(self, path: Path) -> None:
        if not path.is_file():
            return self._json({"error": "없음"}, 404)
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self._send(200, path.read_bytes(), ctype)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 12_000_000:
            raise ValueError("요청이 너무 큽니다")
        return json.loads(self.rfile.read(length) or b"{}")

    # -- routes ---------------------------------------------------------------
    def do_GET(self):
        route = urlparse(self.path).path
        try:
            if route in ("/deck.js", "/deck.css"):
                return self._file(WEB / route[1:])
            if route.startswith("/media/"):
                name = Path(route).name
                return self._file(MEDIA / name)
            if route == "/edit":
                if not self.is_local:
                    return self._json({"error": "편집은 PC에서만 할 수 있습니다"}, 403)
                return self._file(WEB / "editor.html")
            if not self._authorized():
                return self._send(403, "주소에 키가 빠졌습니다. PC의 편집 화면에 나온 주소를 쓰세요."
                                  .encode("utf-8"), "text/plain; charset=utf-8")
            if route in ("/", "/index.html"):
                return self._file(WEB / "panel.html")
            if route == "/api/config":
                return self._json(public_config(CONFIG.get(), self.is_local))
            if route == "/api/state":
                return self._json(current_state())
            if route == "/api/weather":
                return self._json(WEATHER.info())
            if route == "/api/np/art":
                art = NP.art
                if not art:
                    return self._send(404, b"", "image/png")
                ctype = "image/png" if art[:4] == b"\x89PNG" else "image/jpeg"
                return self._send(200, art, ctype, {"Cache-Control": "max-age=3600"})
            if route == "/api/audio/devices":
                return self._json(audio_devices(0))
            if route == "/api/icon":
                q = self._query()
                img = plugins.steam_icon(q["steam"]) if q.get("steam") else winctl.app_icon(q.get("t", ""))
                if img is None:
                    return self._send(404, b"", "image/png")
                ctype = mimetypes.guess_type(img.name)[0] or "image/png"
                return self._send(200, img.read_bytes(), ctype, {"Cache-Control": "max-age=86400"})
            if not self.is_local:
                return self._json({"error": "없음"}, 404)
            if route == "/api/devices":
                return self._json({"devices": HUB.discover()})
            if route == "/api/catalog":
                if self._query().get("refresh"):
                    LIB.scan()
                return self._json({"categories": LIB.catalog(OBS.state), "obs": OBS.info()})
            if route == "/api/weather/search":
                return self._json({"places": weather_mod.search(self._query().get("q", ""))})
            if route == "/api/running":
                return self._json({"apps": winctl.running_apps()})
            return self._json({"error": "없음"}, 404)
        except Exception as exc:
            traceback.print_exc()
            return self._json({"error": str(exc)}, 500)

    do_HEAD = do_GET

    def do_POST(self):
        route = urlparse(self.path).path
        try:
            if not self._authorized():
                return self._json({"error": "키가 맞지 않습니다"}, 403)
            if route == "/api/press":
                body = self._body()
                phase = body.get("phase", "tap")
                if "action" in body and self.is_local:
                    action = body["action"]  # "test" button in the editor
                    if body.get("delay"):
                        # "send in 3 s": time to click another app's keybind recorder first
                        def later(a=action, d=float(body["delay"])):
                            time.sleep(min(d, 10))
                            try:
                                run_action(a)
                            except Exception as exc:
                                log("동작 실패:", exc)
                        threading.Thread(target=later, daemon=True).start()
                        return self._json({"ok": True, "state": current_state()})
                    key = str(body.get("key") or "test")
                else:
                    button = find_button(CONFIG.get(), body.get("page"), int(body.get("index", -1)))
                    if not button:
                        return self._json({"error": "빈 칸"}, 400)
                    action = button["action"]
                    key = f"{body.get('page')}:{int(body.get('index', -1))}"
                try:
                    run_action(action, phase, key)
                except Exception as exc:
                    log("동작 실패:", action.get("type"), "-", exc)
                    return self._json({"ok": False, "error": str(exc), "state": current_state()})
                return self._json({"ok": True, "state": current_state()})
            if route == "/api/media":
                # buttons on the hub's big now-playing view
                body = self._body()
                try:
                    music(body.get("op", "play_pause"), body.get("value"))
                except Exception as exc:
                    return self._json({"ok": False, "error": str(exc)})
                time.sleep(0.4)
                return self._json({"ok": True, "np": NP.state})
            if route == "/api/audio/set":
                # a device picked on the hub's sound overlay
                body = self._body()
                flow = "in" if body.get("flow") == "in" else "out"
                try:
                    op = body.get("op")
                    if op == "step":
                        COM.call(AUDIO.volume_step, float(body.get("value", 5)))
                    elif op == "set":
                        COM.call(AUDIO.volume_set, float(body.get("value", 30)))
                    elif op == "mute":
                        COM.call(AUDIO.mute_toggle)
                    elif op == "mic":
                        COM.call(AUDIO.mic_toggle)
                    else:
                        switch_device(flow, _find_device(audio_devices(0), flow, body.get("id", "")), True)
                except Exception as exc:
                    return self._json({"ok": False, "error": str(exc)})
                return self._json({"ok": True, "devices": audio_devices(0), "state": current_state()})
            if not self.is_local:
                return self._json({"error": "PC에서만 할 수 있습니다"}, 403)
            if route == "/api/config":
                body = self._body()
                old = CONFIG.get()
                body["token"] = old["token"]
                body["port"] = old["port"]
                if body.get("obs") != old.get("obs"):
                    OBS.nudge()
                if body.get("weather") != old.get("weather"):
                    threading.Timer(0.3, WEATHER.nudge).start()
                return self._json({"ok": True, "config": CONFIG.save(body), "rev": CONFIG.rev})
            if route == "/api/cast":
                HUB.cast_now()
                return self._json({"ok": True})
            if route == "/api/upload":
                return self._json({"ok": True, "url": save_upload(self._body())})
            if route == "/api/obs/reconnect":
                OBS.nudge()
                time.sleep(1.2)
                return self._json({"ok": True, "obs": OBS.info()})
            return self._json({"error": "없음"}, 404)
        except Exception as exc:
            traceback.print_exc()
            return self._json({"error": str(exc)}, 500)


# ----------------------------------------------------------------------------
# --add (drag files onto add_app.bat)
# ----------------------------------------------------------------------------
def add_apps(paths: list[str]) -> None:
    cfg = copy.deepcopy(CONFIG.get())
    size = cfg["columns"] * cfg["rows"]
    for raw in paths:
        p = Path(raw.strip('"'))
        label = p.stem if p.suffix else p.name
        button = {"label": label, "icon": "auto",
                  "action": {"type": "open", "target": str(p), "ref": "system.open"}}
        placed = False
        for page in cfg["pages"]:
            for i, b in enumerate(page["buttons"]):
                if b is None:
                    page["buttons"][i] = button
                    placed = True
                    print(f"추가: '{label}' → {page['name']} {i + 1}번 칸")
                    break
            if placed or page.get("folder"):
                if placed:
                    break
        if not placed:
            cfg["pages"].append({"name": f"앱 {len(cfg['pages']) + 1}", "id": "",
                                 "buttons": [button] + [None] * (size - 1)})
            print(f"추가: '{label}' → 새 페이지")
    CONFIG.save(cfg)


# ----------------------------------------------------------------------------
def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Nest Hub 를 스트림덱처럼")
    ap.add_argument("--add", nargs="+", metavar="PATH", help="앱/바로가기 버튼 추가")
    ap.add_argument("--no-browser", action="store_true", help="편집 화면 자동으로 열지 않기")
    args = ap.parse_args()

    if args.add:
        add_apps(args.add)
        return

    first_run = not CONFIG_PATH.exists()
    cfg = CONFIG.get()
    port = int(cfg["port"])
    try:
        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    except OSError:
        print(f"포트 {port} 를 쓸 수 없습니다. 이미 실행 중인지 확인하세요.")
        sys.exit(1)
    server.daemon_threads = True

    print()
    print("  ▣ Nest Deck 실행 중")
    print(f"  · 버튼 편집:  http://localhost:{port}/edit")
    print(f"  · 패널 주소:  {HUB.panel_url(cfg)}   (폰/태블릿 브라우저에서도 열 수 있어요)")
    print("  · 끄려면 이 창을 닫으세요.")
    print()
    HUB.start()
    OBS.start()
    SYS.start()
    WEATHER.start()
    NP.start()
    LIB.scan_async()
    threading.Thread(target=_track_foreground, name="foreground", daemon=True).start()
    if first_run and not args.no_browser:
        webbrowser.open(f"http://localhost:{port}/edit")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
