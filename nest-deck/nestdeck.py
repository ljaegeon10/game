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

import winctl

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
CONFIG_PATH = HERE / "config.json"
EXAMPLE_PATH = HERE / "config.example.json"

try:
    import pychromecast
    from pychromecast.config import APP_DASHCAST
    from pychromecast.controllers.dashcast import DashCastController
except Exception:  # not installed: the panel still works from a phone/browser
    pychromecast = None


def log(*parts) -> None:
    print(time.strftime("[%H:%M:%S]"), *parts, flush=True)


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
        pages = cfg.get("pages") or [{"name": "메인", "buttons": []}]
        size = cfg["columns"] * cfg["rows"]
        for i, page in enumerate(pages):
            page.setdefault("name", f"페이지 {i + 1}")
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
# actions
# ----------------------------------------------------------------------------
def run_action(action: dict) -> None:
    kind = action.get("type")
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
    elif kind == "hotkey":
        winctl.send_combo(action.get("keys", ""))
    elif kind == "open":
        winctl.open_target(action.get("target", ""), action.get("args", ""))
    elif kind == "pause_cast":
        HUB.pause(float(action.get("minutes", 30)))
    elif kind == "page":
        pass  # handled in the panel
    else:
        raise ValueError(f"모르는 동작: {kind}")


def current_state() -> dict:
    try:
        audio = COM.call(AUDIO.state, timeout=5)
    except Exception as exc:
        audio = {"volume": None, "muted": None, "mic_muted": None, "error": str(exc)}
    return {**audio, "rev": CONFIG.rev, "hub": HUB.info()}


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
        if length > 2_000_000:
            raise ValueError("요청이 너무 큽니다")
        return json.loads(self.rfile.read(length) or b"{}")

    # -- routes ---------------------------------------------------------------
    def do_GET(self):
        route = urlparse(self.path).path
        try:
            if route in ("/deck.js", "/deck.css"):
                return self._file(WEB / route[1:])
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
                cfg = CONFIG.get()
                out = {k: v for k, v in cfg.items() if k != "token" or self.is_local}
                if self.is_local:
                    out["panel_url"] = HUB.panel_url(cfg)
                    out["platform"] = sys.platform
                return self._json(out)
            if route == "/api/state":
                return self._json(current_state())
            if route == "/api/icon":
                q = self._query()
                png = winctl.app_icon(q.get("t", ""))
                if png is None:
                    return self._send(404, b"", "image/png")
                return self._send(200, png.read_bytes(), "image/png",
                                  {"Cache-Control": "max-age=86400"})
            if route == "/api/devices" and self.is_local:
                return self._json({"devices": HUB.discover()})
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
                if "action" in body and self.is_local:
                    action = body["action"]  # "test" button in the editor
                else:
                    cfg = CONFIG.get()
                    page = cfg["pages"][int(body["page"])]
                    button = page["buttons"][int(body["index"])]
                    if not button:
                        return self._json({"error": "빈 칸"}, 400)
                    action = button["action"]
                try:
                    run_action(action)
                except Exception as exc:
                    log("동작 실패:", action.get("type"), "-", exc)
                    return self._json({"ok": False, "error": str(exc), "state": current_state()})
                return self._json({"ok": True, "state": current_state()})
            if not self.is_local:
                return self._json({"error": "PC에서만 할 수 있습니다"}, 403)
            if route == "/api/config":
                body = self._body()
                old = CONFIG.get()
                body["token"] = old["token"]
                body["port"] = old["port"]
                return self._json({"ok": True, "config": CONFIG.save(body), "rev": CONFIG.rev})
            if route == "/api/cast":
                HUB.cast_now()
                return self._json({"ok": True})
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
                  "action": {"type": "open", "target": str(p)}}
        placed = False
        for page in cfg["pages"]:
            for i, b in enumerate(page["buttons"]):
                if b is None:
                    page["buttons"][i] = button
                    placed = True
                    print(f"추가: '{label}' → {page['name']} {i + 1}번 칸")
                    break
            if placed:
                break
        if not placed:
            cfg["pages"].append({"name": f"앱 {len(cfg['pages']) + 1}",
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
    if first_run and not args.no_browser:
        webbrowser.open(f"http://localhost:{port}/edit")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
