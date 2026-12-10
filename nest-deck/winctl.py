"""Windows control: audio (speaker / mic), key presses, launching apps, app icons.

Every call that touches COM runs on one worker thread (see ComWorker), so the
HTTP server threads never have to initialise COM themselves.

On a non-Windows machine a fake backend is used, so the panel can be developed
and previewed anywhere.
"""

from __future__ import annotations

import hashlib
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

IS_WIN = sys.platform == "win32"
HERE = Path(__file__).resolve().parent


# ----------------------------------------------------------------------------
# one thread that owns COM
# ----------------------------------------------------------------------------
class ComWorker:
    def __init__(self) -> None:
        self._q: queue.Queue = queue.Queue()
        threading.Thread(target=self._run, name="com-worker", daemon=True).start()

    def _run(self) -> None:
        if IS_WIN:
            import comtypes

            comtypes.CoInitialize()
        while True:
            fn, args, box, done = self._q.get()
            try:
                box["result"] = fn(*args)
            except Exception as exc:  # handed back to the caller
                box["error"] = exc
            done.set()

    def call(self, fn, *args, timeout: float = 10.0):
        box: dict = {}
        done = threading.Event()
        self._q.put((fn, args, box, done))
        if not done.wait(timeout):
            raise TimeoutError("작업이 시간 안에 끝나지 않았습니다")
        if "error" in box:
            raise box["error"]
        return box.get("result")


# ----------------------------------------------------------------------------
# audio
# ----------------------------------------------------------------------------
E_RENDER, E_CAPTURE = 0, 1
E_CONSOLE = 0
DEVICE_STATE_ACTIVE = 1


class WinAudio:
    def __init__(self) -> None:
        from comtypes import CLSCTX_ALL, CLSCTX_INPROC_SERVER, CoCreateInstance
        from pycaw.constants import CLSID_MMDeviceEnumerator
        from pycaw.pycaw import IAudioEndpointVolume, IMMDeviceEnumerator

        self._create = lambda: CoCreateInstance(
            CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, CLSCTX_INPROC_SERVER
        )
        self._iav = IAudioEndpointVolume
        self._ctx = CLSCTX_ALL

    def _volume_of(self, device):
        iface = device.Activate(self._iav._iid_, self._ctx, None)
        return iface.QueryInterface(self._iav)

    def _default(self, flow):
        try:
            return self._volume_of(self._create().GetDefaultAudioEndpoint(flow, E_CONSOLE))
        except Exception:  # no device of that kind plugged in
            return None

    def _all_active(self, flow):
        collection = self._create().EnumAudioEndpoints(flow, DEVICE_STATE_ACTIVE)
        return [self._volume_of(collection.Item(i)) for i in range(collection.GetCount())]

    # -- state ---------------------------------------------------------------
    def state(self) -> dict:
        spk = self._default(E_RENDER)
        mic = self._default(E_CAPTURE)
        return {
            "volume": round(spk.GetMasterVolumeLevelScalar() * 100) if spk else None,
            "muted": bool(spk.GetMute()) if spk else None,
            "mic_muted": bool(mic.GetMute()) if mic else None,
        }

    # -- speaker -------------------------------------------------------------
    def volume_step(self, step: float) -> None:
        spk = self._default(E_RENDER)
        if not spk:
            raise RuntimeError("스피커 장치를 찾지 못했습니다")
        level = spk.GetMasterVolumeLevelScalar() * 100 + step
        spk.SetMasterVolumeLevelScalar(max(0.0, min(100.0, level)) / 100, None)
        if step > 0 and spk.GetMute():
            spk.SetMute(0, None)

    def volume_set(self, percent: float) -> None:
        spk = self._default(E_RENDER)
        if not spk:
            raise RuntimeError("스피커 장치를 찾지 못했습니다")
        spk.SetMasterVolumeLevelScalar(max(0.0, min(100.0, percent)) / 100, None)

    def mute_toggle(self) -> None:
        spk = self._default(E_RENDER)
        if not spk:
            raise RuntimeError("스피커 장치를 찾지 못했습니다")
        spk.SetMute(0 if spk.GetMute() else 1, None)

    # -- microphone ----------------------------------------------------------
    def mic_set(self, muted: bool) -> None:
        # every active microphone, so the one Discord / Zoom picked is covered too
        mics = self._all_active(E_CAPTURE)
        if not mics:
            raise RuntimeError("마이크 장치를 찾지 못했습니다")
        for mic in mics:
            mic.SetMute(1 if muted else 0, None)

    def mic_toggle(self) -> None:
        mic = self._default(E_CAPTURE)
        if not mic:
            raise RuntimeError("마이크 장치를 찾지 못했습니다")
        self.mic_set(not mic.GetMute())


class FakeAudio:
    """Stand-in used off Windows, so the panel can be tried anywhere."""

    def __init__(self) -> None:
        self.s = {"volume": 40, "muted": False, "mic_muted": False}

    def state(self) -> dict:
        return dict(self.s)

    def volume_step(self, step: float) -> None:
        self.s["volume"] = max(0, min(100, round(self.s["volume"] + step)))
        if step > 0:
            self.s["muted"] = False

    def volume_set(self, percent: float) -> None:
        self.s["volume"] = max(0, min(100, round(percent)))

    def mute_toggle(self) -> None:
        self.s["muted"] = not self.s["muted"]

    def mic_set(self, muted: bool) -> None:
        self.s["mic_muted"] = bool(muted)

    def mic_toggle(self) -> None:
        self.s["mic_muted"] = not self.s["mic_muted"]


# ----------------------------------------------------------------------------
# keyboard
# ----------------------------------------------------------------------------
VK = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "lctrl": 0xA2, "rctrl": 0xA3, "lshift": 0xA0, "rshift": 0xA1, "lalt": 0xA4, "ralt": 0xA5,
    "enter": 0x0D, "return": 0x0D, "esc": 0x1B, "escape": 0x1B, "tab": 0x09,
    "space": 0x20, "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D, "ins": 0x2D,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pgup": 0x21, "pagedown": 0x22, "pgdn": 0x22,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "printscreen": 0x2C, "prtsc": 0x2C, "pause": 0x13, "capslock": 0x14, "numlock": 0x90,
    "scrolllock": 0x91, "apps": 0x5D, "menu": 0x5D,
    "volumeup": 0xAF, "volumedown": 0xAE, "volumemute": 0xAD,
    "playpause": 0xB3, "nexttrack": 0xB0, "prevtrack": 0xB1, "stop": 0xB2,
    "hangul": 0x15, "hanja": 0x19,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
}
for _i in range(1, 25):
    VK[f"f{_i}"] = 0x6F + _i
for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
    VK[_c] = ord(_c.upper())
for _i in range(10):
    VK[f"num{_i}"] = 0x60 + _i

EXTENDED = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2C, 0x2D, 0x2E,
            0x5B, 0x5D, 0x90, 0xA3, 0xA5, 0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3}

MEDIA_KEYS = {"play_pause": "playpause", "next": "nexttrack", "prev": "prevtrack", "stop": "stop"}


def parse_combo(combo: str) -> list[int]:
    keys = []
    combo = combo.replace(" ", "").lower()
    if combo.endswith("++"):  # "ctrl++" means ctrl and the +/= key
        combo = combo[:-1] + "plus"
    for part in combo.split("+"):
        if not part:
            continue
        if part == "plus":
            part = "="
        if part not in VK:
            raise ValueError(f"모르는 키 이름: {part}")
        keys.append(VK[part])
    if not keys:
        raise ValueError("단축키가 비어 있습니다")
    return keys


def send_combo(combo: str) -> None:
    keys = parse_combo(combo)
    if not IS_WIN:
        print(f"[fake] 키 입력: {combo}")
        return
    import ctypes

    user32 = ctypes.windll.user32
    KEYUP, EXT = 0x0002, 0x0001
    for vk in keys:
        user32.keybd_event(vk, 0, EXT if vk in EXTENDED else 0, 0)
        time.sleep(0.01)
    for vk in reversed(keys):
        user32.keybd_event(vk, 0, (EXT if vk in EXTENDED else 0) | KEYUP, 0)
        time.sleep(0.01)


# ----------------------------------------------------------------------------
# launching
# ----------------------------------------------------------------------------
def resolve_target(target: str) -> str:
    """Turn 'chrome.exe' or '%APPDATA%\\x.lnk' into a full path where possible."""
    t = os.path.expandvars(target.strip().strip('"'))
    if "://" in t or t.lower().startswith("shell:"):
        return t
    if os.path.exists(t):
        return os.path.abspath(t)
    if IS_WIN:
        import winreg

        name = t if t.lower().endswith(".exe") else t + ".exe"
        key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + name
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, key) as k:
                    value = os.path.expandvars(winreg.QueryValue(k, None)).strip('"')
                    if value and os.path.exists(value):
                        return value
            except OSError:
                pass
    found = shutil.which(t)
    return found or t


def open_target(target: str, args: str = "") -> None:
    if not target:
        raise ValueError("열 대상이 비어 있습니다")
    path = resolve_target(target)
    if not IS_WIN:
        print(f"[fake] 열기: {path} {args}".rstrip())
        return
    if args:
        subprocess.Popen(f'"{path}" {args}', cwd=os.path.dirname(path) or None)
    else:
        os.startfile(path)  # .exe, .lnk, folders, files, https://, discord:// ...


# ----------------------------------------------------------------------------
# app icons
# ----------------------------------------------------------------------------
ICON_CACHE = HERE / "icon_cache"
_icon_lock = threading.Lock()


def app_icon(target: str) -> Path | None:
    """PNG of the icon Windows shows for an app, shortcut or file (cached)."""
    if not IS_WIN or not target:
        return None
    path = resolve_target(target)
    if "://" in path or not os.path.exists(path):
        return None
    try:
        stamp = str(os.path.getmtime(path))
    except OSError:
        stamp = ""
    key = hashlib.sha1((path.lower() + "|" + stamp).encode("utf-8")).hexdigest()[:16]
    out = ICON_CACHE / f"{key}.png"
    miss = ICON_CACHE / f"{key}.none"
    with _icon_lock:
        if out.exists():
            return out
        if miss.exists():
            return None
        ICON_CACHE.mkdir(exist_ok=True)
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(HERE / "tools" / "icon.ps1"), path, str(out)],
                timeout=20, capture_output=True, creationflags=0x08000000,  # no window
            )
        except Exception:
            pass
        if out.exists() and out.stat().st_size > 0:
            return out
        miss.touch()
        return None


def make_audio():
    if IS_WIN:
        return WinAudio()
    return FakeAudio()
