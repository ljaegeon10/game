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
E_CONSOLE, E_MULTIMEDIA, E_COMMUNICATIONS = 0, 1, 2
DEVICE_STATE_ACTIVE, DEVICE_STATE_UNPLUGGED = 1, 8
PKEY_FRIENDLY_NAME = "{A45C254E-DF1C-4EFD-8020-67D146A850E0} 14"
CLSID_POLICY_CONFIG = None  # set on first use (needs comtypes)

_POLICY = {}


def _policy_config():
    """IPolicyConfig: the (undocumented, but long-stable) interface Windows' own sound
    settings use to change the default device. Only SetDefaultEndpoint is called; the
    methods before it are declared just to keep the vtable in order."""
    global CLSID_POLICY_CONFIG
    if "i" in _POLICY:
        return _POLICY["i"]
    from ctypes import c_int
    from ctypes.wintypes import LPCWSTR

    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

    CLSID_POLICY_CONFIG = GUID("{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}")

    class IPolicyConfig(IUnknown):
        _iid_ = GUID("{F8679F50-850A-41CF-9C72-430F290290C8}")
        _methods_ = [COMMETHOD([], HRESULT, name) for name in (
            "GetMixFormat", "GetDeviceFormat", "ResetDeviceFormat", "SetDeviceFormat",
            "GetProcessingPeriod", "SetProcessingPeriod", "GetShareMode", "SetShareMode",
            "GetPropertyValue", "SetPropertyValue")] + [
            COMMETHOD([], HRESULT, "SetDefaultEndpoint", (["in"], LPCWSTR, "deviceId"), (["in"], c_int, "role")),
        ]

    _POLICY["i"] = IPolicyConfig
    return IPolicyConfig


_GENERIC = ("스피커", "헤드폰", "헤드셋", "이어폰", "마이크", "라인", "디지털 오디오", "speakers", "speaker",
            "headphones", "headset", "earphones", "headset earphone", "headset microphone", "microphone", "line", "digital audio", "마이크 배열", "microphone array")


def describe_device(dev_id: str, name: str, connected: bool, flow: str) -> dict:
    """id, name, a short name for a key, and a kind for its icon."""
    import re

    low = name.lower()
    if re.search(r"head ?phone|headset|earphone|earbud|buds|airpods|헤드폰|헤드셋|이어폰|이어버드|hands-free|핸즈프리|\bw[hf]-", low):
        kind = "headphones"
    elif flow == "in":
        kind = "mic"
    elif re.search(r"monitor|display|hdmi|nvidia|tv\b|모니터|displayport|amd high definition", low):
        kind = "monitor"
    else:
        kind = "speaker"
    # "스피커(Realtek(R) Audio)": the part before the brackets is the name the user can set in
    # Windows; when it's still a generic one, the hardware name in the brackets says more
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", name)
    short = name
    if m:
        head, inner = m.group(1).strip(), re.sub(r"^\d+\s*-\s*", "", m.group(2).strip())
        short = inner if head.lower() in _GENERIC else head
    return {"id": dev_id, "name": name, "short": short[:40], "kind": kind, "connected": connected}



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

    # -- devices -------------------------------------------------------------
    def _name(self, dev) -> str:
        """Friendly name ("스피커(Realtek(R) Audio)"), read without touching other properties."""
        try:
            store = dev.OpenPropertyStore(0)  # STGM_READ
            for j in range(store.GetCount()):
                pk = store.GetAt(j)
                if str(pk).upper().startswith(PKEY_FRIENDLY_NAME):
                    return str(store.GetValue(pk).GetValue())
        except Exception:
            pass
        try:
            from pycaw.pycaw import AudioUtilities

            return AudioUtilities.CreateDevice(dev).FriendlyName or dev.GetId()
        except Exception:
            return dev.GetId()

    def _default_id(self, flow, role=E_CONSOLE):
        try:
            return self._create().GetDefaultAudioEndpoint(flow, role).GetId()
        except Exception:
            return None

    def devices(self) -> dict:
        out = {}
        for flow, key in ((E_RENDER, "out"), (E_CAPTURE, "in")):
            items = []
            try:
                col = self._create().EnumAudioEndpoints(flow, DEVICE_STATE_ACTIVE | DEVICE_STATE_UNPLUGGED)
                for i in range(col.GetCount()):
                    dev = col.Item(i)
                    items.append(describe_device(dev.GetId(), self._name(dev), dev.GetState() == DEVICE_STATE_ACTIVE, key))
            except Exception:
                pass
            out[key] = items
            out["default_" + key] = self._default_id(flow)
            out["comm_" + key] = self._default_id(flow, E_COMMUNICATIONS)
        return out

    def set_default(self, device_id: str, comms: bool = True) -> None:
        from comtypes import CLSCTX_ALL, CoCreateInstance

        iface = _policy_config()  # also sets CLSID_POLICY_CONFIG
        policy = CoCreateInstance(CLSID_POLICY_CONFIG, iface, CLSCTX_ALL)
        roles = (E_CONSOLE, E_MULTIMEDIA, E_COMMUNICATIONS) if comms else (E_CONSOLE, E_MULTIMEDIA)
        for role in roles:
            policy.SetDefaultEndpoint(device_id, role)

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
        self.devs = {
            "out": [describe_device("{fake-out-1}", "스피커(Realtek(R) Audio)", True, "out"),
                    describe_device("{fake-out-2}", "헤드폰(WH-1000XM4 Stereo)", True, "out"),
                    describe_device("{fake-out-3}", "LG ULTRAGEAR(NVIDIA High Definition Audio)", True, "out"),
                    describe_device("{fake-out-4}", "헤드폰(AirPods Pro)", False, "out")],
            "in": [describe_device("{fake-in-1}", "마이크(Realtek(R) Audio)", True, "in"),
                   describe_device("{fake-in-2}", "헤드셋(WH-1000XM4 Hands-Free AG Audio)", True, "in")],
        }
        self.default = {"out": "{fake-out-1}", "in": "{fake-in-1}"}

    def devices(self) -> dict:
        d = {k: [dict(x) for x in v] for k, v in self.devs.items()}
        for k in ("out", "in"):
            d["default_" + k] = d["comm_" + k] = self.default[k]
        return d

    def set_default(self, device_id: str, comms: bool = True) -> None:
        for k, items in self.devs.items():
            if any(x["id"] == device_id for x in items):
                self.default[k] = device_id
                print("[fake] 기본 장치:", next(x["name"] for x in items if x["id"] == device_id))
                return
        raise RuntimeError("없는 장치")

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


def _key_event(vk: int, up: bool) -> None:
    import ctypes

    user32 = ctypes.windll.user32
    scan = user32.MapVirtualKeyW(vk, 0)
    flags = (0x0001 if vk in EXTENDED else 0) | (0x0002 if up else 0)
    user32.keybd_event(vk, scan, flags, 0)


def keys_down(combo: str) -> None:
    keys = parse_combo(combo)
    if not IS_WIN:
        print(f"[fake] 키 누름: {combo}")
        return
    for vk in keys:
        _key_event(vk, False)
        time.sleep(0.01)


def keys_up(combo: str) -> None:
    keys = parse_combo(combo)
    if not IS_WIN:
        print(f"[fake] 키 뗌: {combo}")
        return
    for vk in reversed(keys):
        _key_event(vk, True)
        time.sleep(0.01)


def send_combo(combo: str) -> None:
    parse_combo(combo)  # validate before pressing anything
    if not IS_WIN:
        print(f"[fake] 키 입력: {combo}")
        return
    keys_down(combo)
    time.sleep(0.03)
    keys_up(combo)


def type_text(text: str) -> None:
    """Types any text (Korean included) into the focused window."""
    if not IS_WIN:
        print(f"[fake] 글자 입력: {text!r}")
        return
    import ctypes
    from ctypes import wintypes

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]

    send = ctypes.windll.user32.SendInput
    UNICODE, KEYUP = 0x0004, 0x0002

    def unit(code: int, up: bool) -> INPUT:
        i = INPUT(type=1)
        i.u.ki = KEYBDINPUT(0, code, UNICODE | (KEYUP if up else 0), 0, 0)
        return i

    for line_no, line in enumerate(text.replace("\r\n", "\n").split("\n")):
        if line_no:
            send_combo("enter")
        data = line.encode("utf-16-le")
        codes = [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]
        for code in codes:
            arr = (INPUT * 2)(unit(code, False), unit(code, True))
            send(2, arr, ctypes.sizeof(INPUT))
            time.sleep(0.004)


# ----------------------------------------------------------------------------
# windows (which app is in front, bringing an app forward)
# ----------------------------------------------------------------------------
if IS_WIN:
    import ctypes
    from ctypes import wintypes

    _u32 = ctypes.windll.user32
    _k32 = ctypes.windll.kernel32
    _u32.GetForegroundWindow.restype = wintypes.HWND
    _u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _u32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _u32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _u32.BringWindowToTop.argtypes = [wintypes.HWND]
    _u32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _u32.IsIconic.argtypes = [wintypes.HWND]
    _u32.IsWindowVisible.argtypes = [wintypes.HWND]
    _u32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _u32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    _u32.GetWindow.restype = wintypes.HWND
    _u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    _u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD)]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _exe_of(hwnd) -> str:
    pid = wintypes.DWORD()
    _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = _k32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if _k32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value
        return ""
    finally:
        _k32.CloseHandle(handle)


def foreground_exe() -> str:
    """File name (lower case) of the app in front, e.g. 'obs64.exe'."""
    if not IS_WIN:
        return os.environ.get("NESTDECK_FAKE_FG", "")
    hwnd = _u32.GetForegroundWindow()
    return os.path.basename(_exe_of(hwnd)).lower() if hwnd else ""


def app_windows() -> list[dict]:
    """Visible top-level app windows: [{hwnd, exe, path, title}]."""
    if not IS_WIN:
        return [{"hwnd": 1, "exe": "discord.exe", "path": "", "title": "Discord"},
                {"hwnd": 2, "exe": "obs64.exe", "path": "", "title": "OBS 30.2"}]
    found = []

    def visit(hwnd, _):
        if not _u32.IsWindowVisible(hwnd) or _u32.GetWindow(hwnd, 4):  # GW_OWNER
            return True
        if _u32.GetWindowLongW(hwnd, -20) & 0x80:  # WS_EX_TOOLWINDOW
            return True
        n = _u32.GetWindowTextLengthW(hwnd)
        if n <= 0:
            return True
        title = ctypes.create_unicode_buffer(n + 1)
        _u32.GetWindowTextW(hwnd, title, n + 1)
        path = _exe_of(hwnd)
        if path:
            found.append({"hwnd": hwnd, "exe": os.path.basename(path).lower(), "path": path,
                          "title": title.value})
        return True

    _u32.EnumWindows(_ENUM(visit), 0)
    return found


def running_apps() -> list[dict]:
    seen, out = set(), []
    for w in app_windows():
        if w["exe"] in seen or w["exe"] in ("explorer.exe", "applicationframehost.exe",
                                            "textinputhost.exe", "shellexperiencehost.exe"):
            continue
        seen.add(w["exe"])
        out.append({"exe": w["exe"], "title": w["title"], "path": w["path"]})
    return out


def _focus(hwnd) -> bool:
    if _u32.IsIconic(hwnd):
        _u32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = _u32.GetForegroundWindow()
    me = _k32.GetCurrentThreadId()
    other = _u32.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = bool(other and other != me and _u32.AttachThreadInput(me, other, True))
    try:
        _u32.BringWindowToTop(hwnd)
        _u32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            _u32.AttachThreadInput(me, other, False)
    if _u32.GetForegroundWindow() != hwnd:
        # Windows only lets the app that last had input steal focus; a tap of Alt counts
        _key_event(0x12, False)
        _key_event(0x12, True)
        _u32.SetForegroundWindow(hwnd)
    for _ in range(25):
        if _u32.GetForegroundWindow() == hwnd:
            return True
        time.sleep(0.02)
    return False


def _exe_list(exes) -> list[str]:
    if isinstance(exes, str):
        exes = exes.replace(";", ",").split(",")
    return [e.strip().lower() for e in exes if e and e.strip()]


def send_to_app(combo: str, exes, restore: bool = True) -> None:
    """Bring the app forward, press the keys there, then go back to where you were."""
    names = _exe_list(exes)
    parse_combo(combo)
    if not IS_WIN:
        print(f"[fake] {names} 창으로 키 입력: {combo}")
        return
    windows = [w for w in app_windows() if w["exe"] in names]
    if not windows:
        raise RuntimeError(f"{', '.join(names)} 이(가) 실행 중이 아닙니다")
    prev = _u32.GetForegroundWindow()
    target = windows[0]["hwnd"]
    if prev != target and not _focus(target):
        raise RuntimeError("앱 창을 앞으로 가져오지 못했습니다")
    time.sleep(0.06)
    send_combo(combo)
    if restore and prev and prev != target:
        time.sleep(0.12)
        _focus(prev)


def focus_app(exes) -> None:
    names = _exe_list(exes)
    if not IS_WIN:
        print(f"[fake] 앱 앞으로: {names}")
        return
    windows = [w for w in app_windows() if w["exe"] in names]
    if not windows:
        raise RuntimeError(f"{', '.join(names)} 이(가) 실행 중이 아닙니다")
    _focus(windows[0]["hwnd"])


# ----------------------------------------------------------------------------
# system
# ----------------------------------------------------------------------------
def system(op: str) -> None:
    if not IS_WIN:
        print(f"[fake] 시스템: {op}")
        return
    import ctypes

    if op == "lock":
        ctypes.windll.user32.LockWorkStation()
    elif op == "sleep":
        ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
    elif op == "monitor_off":
        # SC_MONITORPOWER, 2 = off; posted so a hung window can't block us
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
    else:
        raise ValueError(f"모르는 시스템 동작: {op}")


def run_command(command: str, show: bool = False) -> None:
    if not command.strip():
        raise ValueError("명령이 비어 있습니다")
    if not IS_WIN:
        print(f"[fake] 명령 실행: {command}")
        return
    flags = 0x00000010 if show else 0x08000000  # CREATE_NEW_CONSOLE / CREATE_NO_WINDOW
    subprocess.Popen(command, shell=True, creationflags=flags, cwd=os.path.expanduser("~"))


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
    if path.lower().startswith("shell:"):
        # Store/UWP apps (shell:AppsFolder\\...) open reliably through explorer
        subprocess.Popen(["explorer.exe", path])
    elif args:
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
