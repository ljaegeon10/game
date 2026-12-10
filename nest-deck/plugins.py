"""Action catalog ("plugins") and installed-app detection.

The editor shows these as the action list on the right. Each item is a template:
dropping it on a key copies `template` into the key's action (plus `ref`, the
item id), and `fields` says which settings the property inspector shows.

Field types: text, textarea, number, check, select (options), source (a list
filled at run time: obs_scenes, obs_inputs, obs_sources, pages), hotkey, app.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

import winctl

IS_WIN = winctl.IS_WIN


def _env(name: str) -> str:
    return os.environ.get(name, "")


def _first_existing(*paths) -> str | None:
    for p in paths:
        if p and os.path.exists(p):
            return str(p)
    return None


# ----------------------------------------------------------------------------
# installed apps (Start menu)
# ----------------------------------------------------------------------------
SKIP_WORDS = ("uninstall", "제거", "언인스톨", "readme", "help", "도움말", "website", "웹 사이트",
              "license", "manual", "documentation", "release notes", "what's new", "삭제")


def _store_apps() -> list[dict]:
    """Store / UWP apps from Get-StartApps (they have no .lnk)."""
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True,
                             timeout=25, creationflags=0x08000000).stdout.decode("utf-8", "replace")
        data = json.loads(out or "[]")
    except Exception:
        return []
    if isinstance(data, dict):
        data = [data]
    return [{"name": d["Name"], "target": "shell:AppsFolder\\" + d["AppID"]}
            for d in data if d.get("Name") and "!" in (d.get("AppID") or "")]


def scan_start_menu() -> list[dict]:
    if not IS_WIN:
        return [{"name": n, "target": t} for n, t in [
            ("Discord", r"C:\Users\me\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Discord Inc\Discord.lnk"),
            ("OBS Studio", r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\OBS Studio\OBS Studio (64bit).lnk"),
            ("Steam", r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Steam\Steam.lnk"),
            ("Google Chrome", r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Google Chrome.lnk"),
            ("Spotify", r"C:\Users\me\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Spotify.lnk"),
            ("카카오톡", r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\카카오톡\카카오톡.lnk"),
            ("메모장", "shell:AppsFolder\\Microsoft.WindowsNotepad_8wekyb3d8bbwe!App"),
            ("Visual Studio Code", r"C:\Users\me\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Visual Studio Code\Visual Studio Code.lnk"),
        ]]
    roots = [Path(_env("ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
             Path(_env("APPDATA")) / "Microsoft/Windows/Start Menu/Programs"]
    apps: dict[str, dict] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if p.suffix.lower() not in (".lnk", ".url"):
                continue
            low = p.stem.lower()
            if any(w in low for w in SKIP_WORDS):
                continue
            apps.setdefault(low, {"name": p.stem, "target": str(p)})
    for app in _store_apps():
        apps.setdefault(app["name"].lower(), app)
    return sorted(apps.values(), key=lambda a: a["name"].lower())


# ----------------------------------------------------------------------------
# Steam
# ----------------------------------------------------------------------------
def steam_root() -> str | None:
    if not IS_WIN:
        return None
    import winreg

    for hive, key, value in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                             (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as k:
                path = winreg.QueryValueEx(k, value)[0]
                if path and os.path.isdir(path):
                    return os.path.normpath(path)
        except OSError:
            pass
    return None


STEAM_SKIP = re.compile(r"redistributable|steamworks|steam linux runtime|proton|steamvr|soundtrack", re.I)


def steam_games() -> list[dict]:
    root = steam_root()
    if not root:
        if IS_WIN:
            return []
        return [{"appid": "730", "name": "Counter-Strike 2"}, {"appid": "570", "name": "Dota 2"},
                {"appid": "1172470", "name": "Apex Legends"}]
    libraries = {root}
    vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="replace")):
            libraries.add(m.group(1).replace("\\\\", "\\"))
    games = {}
    for lib in libraries:
        for acf in (Path(lib) / "steamapps").glob("appmanifest_*.acf"):
            try:
                text = acf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            appid = re.search(r'"appid"\s+"(\d+)"', text)
            name = re.search(r'"name"\s+"([^"]*)"', text)
            if appid and name and not STEAM_SKIP.search(name.group(1)):
                games[appid.group(1)] = {"appid": appid.group(1), "name": name.group(1)}
    return sorted(games.values(), key=lambda g: g["name"].lower())


def steam_icon(appid: str) -> Path | None:
    root = steam_root()
    if not root or not appid.isdigit():
        return None
    cache = Path(root) / "appcache" / "librarycache"
    old = cache / f"{appid}_icon.jpg"
    if old.exists():
        return old
    folder = cache / appid
    if folder.is_dir():
        # newer Steam keeps the small app icon as <sha1>.jpg next to header.jpg etc.
        for f in folder.iterdir():
            if re.fullmatch(r"[0-9a-f]{40}\.jpg", f.name):
                return f
        for name in ("logo.png", "header.jpg"):
            if (folder / name).exists():
                return folder / name
    header = cache / f"{appid}_header.jpg"
    return header if header.exists() else None


# ----------------------------------------------------------------------------
# which apps are installed
# ----------------------------------------------------------------------------
def detect(start_menu: list[dict]) -> dict[str, str | None]:
    names = {a["name"].lower(): a["target"] for a in start_menu}

    def menu(*prefixes):
        for n, t in names.items():
            if any(n.startswith(p) for p in prefixes):
                return t
        return None

    local, roaming, pf = _env("LOCALAPPDATA"), _env("APPDATA"), _env("ProgramFiles")
    pf86 = _env("ProgramFiles(x86)")
    found = {
        "discord": _first_existing(os.path.join(local, "Discord", "Update.exe")) if IS_WIN else None,
        "obs": _first_existing(os.path.join(pf, "obs-studio", "bin", "64bit", "obs64.exe")) if IS_WIN else None,
        "steam": steam_root(),
        "zoom": _first_existing(os.path.join(roaming, "Zoom", "bin", "Zoom.exe")) if IS_WIN else None,
        "spotify": _first_existing(os.path.join(roaming, "Spotify", "Spotify.exe")) if IS_WIN else None,
        "chrome": None,
        "edge": None,
        "nvidia": _first_existing(os.path.join(pf, "NVIDIA Corporation", "NVIDIA app"),
                                  os.path.join(pf, "NVIDIA Corporation", "NVIDIA GeForce Experience"),
                                  os.path.join(pf86 or pf, "NVIDIA Corporation", "NVIDIA GeForce Experience"))
        if IS_WIN else None,
        "teams": None,
    }
    if IS_WIN:
        for key, exe in (("chrome", "chrome.exe"), ("edge", "msedge.exe")):
            p = winctl.resolve_target(exe)
            found[key] = p if os.path.isabs(p) and os.path.exists(p) else None
    found["discord"] = found["discord"] or menu("discord")
    found["obs"] = found["obs"] or menu("obs studio")
    found["zoom"] = found["zoom"] or menu("zoom")
    found["spotify"] = found["spotify"] or menu("spotify")
    found["chrome"] = found["chrome"] or menu("google chrome", "chrome")
    found["edge"] = found["edge"] or menu("microsoft edge")
    found["nvidia"] = found["nvidia"] or menu("nvidia app", "geforce experience")
    found["teams"] = menu("microsoft teams", "teams")
    found["steam"] = found["steam"] or menu("steam")
    return found


# ----------------------------------------------------------------------------
# catalog
# ----------------------------------------------------------------------------
F_KEYS = {"key": "keys", "type": "hotkey", "label": "보낼 단축키"}
F_HOLD = {"key": "hold", "type": "check", "label": "누르고 있는 동안 키 유지 (푸시투토크)"}
F_RESTORE = {"key": "restore", "type": "check", "label": "보낸 뒤 원래 보던 창으로 돌아가기"}


def F_FOCUS(default_hint: str = "") -> dict:
    return {"key": "focus", "type": "app", "label": "이 앱 창으로 보내기",
            "hint": "비워 두면 지금 앞에 있는 창이나 전역 단축키로 갑니다. 여러 개면 쉼표로 구분 " + default_hint}


F_COMMS = {"key": "comms", "type": "check", "label": "통화용 기본 장치도 같이 바꾸기 (디스코드·줌 등이 '기본값'을 쓸 때)"}


def item(id_, name, icon, template, fields=(), desc="", label=None, color=None, hold=False):
    out = {"id": id_, "name": name, "icon": icon, "template": template, "fields": list(fields),
           "desc": desc, "label": label if label is not None else name}
    if color:
        out["color"] = color
    if hold:
        out["hold"] = True
    return out


def app_keys(id_, name, icon, keys, exes, desc="", hold=False, label=None, restore=True, color=None):
    """An app action done by pressing that app's own shortcut."""
    tpl = {"type": "hotkey", "keys": keys, "focus": exes, "restore": restore}
    if hold:
        tpl["hold"] = True
        tpl["focus"] = ""
    fields = [F_KEYS, F_FOCUS(), F_RESTORE] + ([F_HOLD] if hold else [])
    return item(id_, name, icon, tpl, fields, desc, label=label, color=color, hold=hold)


DISCORD_SETUP = ("전역 단축키로 쓰려면: 디스코드 → 사용자 설정 → 단축키 → '단축키 추가' → 동작을 고르고 "
                 "'단축키 녹음'을 누른 다음, 여기서 '3초 뒤 보내기'를 눌러 디스코드에 그 키를 등록하세요. "
                 "그러면 게임 중에도 창 전환 없이 바로 먹힙니다.")


def build_catalog(start_menu: list[dict], installed: dict, games: list[dict], obs_info: dict) -> list[dict]:
    pages_src = {"key": "page", "type": "source", "source": "pages", "label": "갈 페이지"}
    cats = []

    cats.append({"id": "audio", "name": "오디오", "icon": "vol", "actions": [
        item("audio.mic", "마이크 켜기/끄기", "mic", {"type": "mic_toggle"},
             desc="윈도우의 모든 마이크를 끄고 켭니다. 디스코드·줌·게임 어디서든 적용. 꺼지면 빨갛게 표시됩니다.",
             label="마이크"),
        item("audio.mic_mute", "마이크 끄기", "micOff", {"type": "mic_mute"}),
        item("audio.mic_unmute", "마이크 켜기", "mic", {"type": "mic_unmute"}),
        item("audio.vol_up", "볼륨 올리기", "volUp", {"type": "volume", "step": 5},
             [{"key": "step", "type": "number", "label": "한 번에 (%)"}], label="볼륨 +"),
        item("audio.vol_down", "볼륨 내리기", "volDown", {"type": "volume", "step": -5},
             [{"key": "step", "type": "number", "label": "한 번에 (%, 음수)"}], label="볼륨 -"),
        item("audio.vol_set", "볼륨 맞추기", "vol", {"type": "volume", "set": 30},
             [{"key": "set", "type": "number", "label": "볼륨 (0–100)"}], label="볼륨 30"),
        item("audio.mute", "소리 끄기/켜기", "volX", {"type": "mute_toggle"}, label="소리 끄기"),
        item("audio.switch", "스피커 ↔ 이어폰", "headphones",
             {"type": "audio_device", "mode": "toggle", "a": "", "b": "", "a_label": "스피커", "b_label": "이어폰",
              "comms": True},
             [{"key": "a", "type": "source", "source": "audio_out", "label": "스피커로 쓸 장치",
               "none": "자동 (스피커로 보이는 장치)"},
              {"key": "b", "type": "source", "source": "audio_out", "label": "이어폰으로 쓸 장치",
               "none": "자동 (헤드폰으로 보이는 장치)"},
              {"key": "a_label", "type": "text", "label": "스피커일 때 키 글자"},
              {"key": "b_label", "type": "text", "label": "이어폰일 때 키 글자"},
              {"key": "a_mic", "type": "source", "source": "audio_in", "label": "스피커일 때 마이크", "none": "바꾸지 않음"},
              {"key": "b_mic", "type": "source", "source": "audio_in", "label": "이어폰일 때 마이크", "none": "바꾸지 않음",
               "hint": "헤드셋 마이크로 같이 바꾸고 싶을 때"},
              F_COMMS],
             desc="누를 때마다 소리가 나오는 장치를 스피커와 이어폰(헤드셋) 사이에서 바꿉니다. "
                  "키에 지금 쓰는 쪽이 표시돼요. 마이크도 같이 바꿀 수 있어요.",
             label=""),
        item("audio.out_set", "출력 장치로 바꾸기", "vol",
             {"type": "audio_device", "mode": "set", "device": "", "comms": True},
             [{"key": "device", "type": "source", "source": "audio_out", "label": "바꿀 장치"},
              {"key": "mic", "type": "source", "source": "audio_in", "label": "마이크도 같이", "none": "바꾸지 않음"},
              F_COMMS],
             desc="누르면 소리가 이 장치로 나옵니다. 지금 쓰는 장치면 키가 빛나요.", label=""),
        item("audio.out_cycle", "출력 장치 돌아가며", "repeat", {"type": "audio_device", "mode": "cycle", "comms": True},
             [F_COMMS], desc="누를 때마다 연결된 출력 장치를 차례로 바꿉니다. 키에 지금 장치 이름이 나와요.", label=""),
        item("audio.in_set", "마이크 장치로 바꾸기", "mic",
             {"type": "audio_device", "flow": "in", "mode": "set", "device": "", "comms": True},
             [{"key": "device", "type": "source", "source": "audio_in", "label": "바꿀 마이크"}, F_COMMS],
             desc="기본 마이크를 이 장치로 바꿉니다.", label=""),
        item("audio.menu", "사운드 장치 고르기", "sliders", {"type": "audio_device", "mode": "menu"},
             desc="누르면 허브에 출력 장치·마이크 목록과 볼륨이 떠서 바로 골라 바꿀 수 있어요.", label="사운드"),
    ]})

    cats.append({"id": "media", "name": "미디어", "icon": "playPause", "actions": [
        item("media.play", "재생 / 일시정지", "playPause", {"type": "media", "key": "play_pause"},
             desc="유튜브, 스포티파이, 멜론 등 지금 재생 중인 것에 적용됩니다.", label="재생 / 정지"),
        item("media.next", "다음 곡", "next", {"type": "media", "key": "next"}),
        item("media.prev", "이전 곡", "prev", {"type": "media", "key": "prev"}),
        item("media.stop", "정지", "stop", {"type": "media", "key": "stop"}),
    ]})

    cats.append({"id": "deck", "name": "Nest Deck", "icon": "layers", "actions": [
        item("deck.multi", "멀티 액션 (매크로)", "list", {"type": "multi", "steps": []},
             desc="여러 동작을 순서대로 실행합니다. 키를 고른 뒤 오른쪽 목록에서 동작을 눌러 단계로 넣으세요.",
             label="매크로"),
        item("deck.delay", "대기", "clock", {"type": "delay", "ms": 500},
             [{"key": "ms", "type": "number", "label": "기다릴 시간 (ms, 1000 = 1초)"}],
             desc="멀티 액션 안에서 다음 단계 전에 기다립니다."),
        item("deck.folder", "폴더", "folder", {"type": "folder", "page": ""},
             desc="누르면 버튼이 더 들어 있는 폴더로 들어갑니다. 폴더 안에서는 아래 '뒤로'로 나옵니다.",
             label="폴더"),
        item("deck.page", "페이지 이동", "layers", {"type": "page", "page": "next"}, [pages_src],
             label="다음 페이지"),
        item("deck.hide", "허브에서 덱 숨기기", "eyeOff", {"type": "pause_cast", "minutes": 30},
             [{"key": "minutes", "type": "number", "label": "숨길 시간 (분)"}],
             desc="허브를 평소 화면으로 돌려놓았다가 시간이 지나면 다시 띄웁니다.", label="덱 숨기기"),
    ]})

    press_f = {"key": "press", "type": "select", "label": "누르면",
               "options": [["overlay", "허브에 큰 모니터 화면"], ["taskmgr", "PC에서 작업 관리자 열기"],
                           ["none", "아무것도 안 함"]]}

    def mon(metric, name, icon, label):
        return item(f"monitor.{metric}", name, icon, {"type": "monitor", "metric": metric, "press": "overlay"},
                    [press_f], label=label)

    cats.append({"id": "monitor", "name": "시스템 모니터", "icon": "activity", "actions": [
        mon("cpu", "CPU 사용률", "cpu", "CPU"),
        mon("ram", "메모리 사용률", "memory", "RAM"),
        mon("gpu", "GPU 사용률 (NVIDIA)", "zap", "GPU"),
        mon("gpu_temp", "GPU 온도 (NVIDIA)", "thermometer", "GPU 온도"),
        mon("vram", "그래픽 메모리 (NVIDIA)", "memory", "VRAM"),
        mon("net_down", "다운로드 속도", "download", "다운로드"),
        mon("net_up", "업로드 속도", "upload", "업로드"),
        mon("disk", "C 드라이브 사용량", "hardDrive", "C:"),
    ]})

    tz_opts = [["", "이 기기 시간"], ["Asia/Seoul", "서울"], ["Asia/Tokyo", "도쿄"], ["Asia/Shanghai", "베이징 · 상하이"],
               ["Asia/Hong_Kong", "홍콩"], ["Asia/Taipei", "타이베이"], ["Asia/Bangkok", "방콕"],
               ["Asia/Ho_Chi_Minh", "호찌민"], ["Asia/Singapore", "싱가포르"], ["Asia/Kolkata", "인도"],
               ["Asia/Dubai", "두바이"], ["Europe/Moscow", "모스크바"], ["Europe/Istanbul", "이스탄불"],
               ["Europe/Berlin", "베를린"], ["Europe/Paris", "파리"], ["Europe/London", "런던"],
               ["America/New_York", "뉴욕"], ["America/Chicago", "시카고"], ["America/Denver", "덴버"],
               ["America/Los_Angeles", "로스앤젤레스"], ["America/Vancouver", "밴쿠버"],
               ["America/Sao_Paulo", "상파울루"], ["Pacific/Honolulu", "하와이"], ["Australia/Sydney", "시드니"],
               ["Pacific/Auckland", "오클랜드"]]
    clock_fields = [
        {"key": "style", "type": "select", "label": "모양", "options": [["digital", "숫자"], ["analog", "바늘"]]},
        {"key": "tz", "type": "select", "label": "시간대", "options": tz_opts},
        {"key": "seconds", "type": "check", "label": "초 보이기"},
    ]
    weather_press = {"key": "press", "type": "select", "label": "누르면",
                     "options": [["overlay", "허브에 자세한 날씨"], ["none", "아무것도 안 함"]]}
    timer_desc = "누르면 시작 / 일시정지, 길게 누르면 처음으로. 다 되면 키가 깜빡이고 허브에서 알림음이 납니다."
    cats.append({"id": "info", "name": "정보 위젯", "icon": "sun", "actions": [
        item("info.clock", "시계", "clock", {"type": "clock", "style": "digital", "tz": "", "seconds": False},
             clock_fields, label="", desc="12시간 / 24시간 표시는 '꾸미기 → 상단바'에서 바꿉니다."),
        item("info.analog", "바늘 시계", "clock", {"type": "clock", "style": "analog", "tz": "", "seconds": True},
             clock_fields, label=""),
        item("info.world", "세계 시계", "globe", {"type": "clock", "style": "digital", "tz": "America/New_York",
                                                 "seconds": False},
             clock_fields, label="뉴욕", desc="시간대를 고르고 제목에 도시 이름을 쓰세요."),
        item("info.calendar", "날짜", "calendar", {"type": "calendar", "style": "day"},
             [{"key": "style", "type": "select", "label": "모양",
               "options": [["day", "오늘 날짜 크게"], ["month", "이번 달 달력"]]}], label=""),
        item("info.weather", "지금 날씨", "cloudSun", {"type": "weather", "show": "now", "press": "overlay"},
             [{"key": "show", "type": "select", "label": "보여줄 것", "options": [
                 ["now", "지금 날씨"], ["today", "오늘 최고 / 최저"], ["tomorrow", "내일 날씨"],
                 ["hourly", "몇 시간 뒤까지"], ["air", "미세먼지"], ["detail", "체감 · 습도 · 바람"]]},
              weather_press],
             label="", desc="지역은 '꾸미기 → 날씨'에서 정합니다. 날씨 정보: Open-Meteo"),
        item("info.forecast", "시간별 날씨", "cloudRain", {"type": "weather", "show": "hourly", "press": "overlay"},
             [weather_press], label=""),
        item("info.air", "미세먼지", "wind", {"type": "weather", "show": "air", "press": "overlay"},
             [weather_press], label="", desc="환경부 기준(좋음·보통·나쁨·매우나쁨)으로 색이 바뀝니다."),
        item("info.timer", "타이머", "timer", {"type": "timer", "minutes": 5, "seconds": 0},
             [{"key": "minutes", "type": "number", "label": "분"}, {"key": "seconds", "type": "number", "label": "초"}],
             label="타이머", desc=timer_desc),
        item("info.stopwatch", "스톱워치", "stopwatch", {"type": "stopwatch"}, [], label="스톱워치",
             desc="누르면 시작 / 멈춤, 길게 누르면 0으로."),
        item("info.dday", "D-day", "flag", {"type": "dday", "date": ""},
             [{"key": "date", "type": "date", "label": "날짜"}], label="D-day",
             desc="제목에 무슨 날인지 쓰세요 (예: 여행, 시험)."),
        item("info.note", "메모", "sticky", {"type": "note", "text": "메모"},
             [{"key": "text", "type": "textarea", "label": "보일 글자"}], label="",
             desc="키에 글자만 크게 보입니다."),
        item("info.home", "홈 화면 보기", "home", {"type": "home"}, [], label="홈",
             desc="허브에 시계·날씨 홈 화면을 띄웁니다. 화면을 누르면 덱으로 돌아옵니다. 홈 화면 모양은 '꾸미기 → 홈 화면'에서."),
        item("info.theme", "테마 바꾸기", "palette", {"type": "theme", "preset": "next"},
             [{"key": "preset", "type": "select", "label": "테마", "options": [
                 ["next", "누를 때마다 다음 테마"], ["studio", "스튜디오"], ["oled", "OLED 블랙"],
                 ["midnight", "미드나잇"], ["neon", "네온"], ["sunset", "선셋"], ["forest", "포레스트"],
                 ["paper", "화이트"]]}], label="테마"),
    ]})

    def mus(op, name, icon, label=None, value=None, fields=(), desc=""):
        tpl = {"type": "music", "op": op}
        if value is not None:
            tpl["value"] = value
        return item(f"music.{op}" + ("" if value is None else ("_fwd" if value > 0 else "_back")), name, icon, tpl,
                    fields, desc=desc, label=label if label is not None else name, color="#4cd28a")

    cats.append({"id": "music", "name": "음악", "icon": "music", "setup": (
        "스포티파이, 유튜브 뮤직·유튜브(브라우저), 멜론, 지니, 애플 뮤직 등 윈도우 볼륨 창에 곡이 뜨는 앱이면 "
        "지금 재생 중인 곡을 보고 바로 조종할 수 있어요. 따로 로그인할 필요가 없습니다."), "actions": [
        item("music.now", "지금 재생 중 (앨범 사진 + 제목)", "music", {"type": "nowplaying", "press": "play_pause"},
             [{"key": "press", "type": "select", "label": "누르면", "options": [
                 ["play_pause", "재생 / 일시정지"], ["next", "다음 곡"], ["overlay", "허브에 큰 플레이어"],
                 ["none", "아무것도 안 함"]]}], label="", color="#4cd28a",
             desc="곡 제목·가수·앨범 사진·재생 위치가 키에 나옵니다. '허브에 큰 플레이어'로 하면 허브에서 "
                  "이전·다음·셔플·반복·위치 이동까지 할 수 있어요."),
        mus("play_pause", "재생 / 일시정지", "playPause", "재생"),
        mus("next", "다음 곡", "next"),
        mus("prev", "이전 곡", "prev"),
        mus("shuffle", "셔플 켜기/끄기", "shuffle", "셔플", desc="켜져 있으면 키가 파랗게 켜집니다. 앱이 지원해야 합니다."),
        mus("repeat", "반복 (끔 → 전체 → 한 곡)", "repeat", "반복"),
        mus("skip", "10초 앞으로", "fwd", "+10초", value=10,
            fields=[{"key": "value", "type": "number", "label": "몇 초 (뒤로는 -10)"}]),
        mus("skip", "10초 뒤로", "back", "-10초", value=-10,
            fields=[{"key": "value", "type": "number", "label": "몇 초 (뒤로는 -10)"}]),
        item("music.open", "플레이리스트 · 앨범 열기", "list",
             {"type": "music_open", "target": "spotify:playlist:", "play_after": 0},
             [{"key": "target", "type": "text", "label": "주소",
               "hint": "스포티파이: 플레이리스트 … → 공유 → '스포티파이 URI 복사' (안 보이면 Alt 누른 채로) 또는 링크 복사. "
                       "멜론·유튜브 뮤직 등은 웹 주소를 넣으세요."},
              {"key": "play_after", "type": "number", "label": "연 뒤 몇 초 있다가 재생 누르기 (0 = 안 누름)"}],
             label="플레이리스트", color="#4cd28a",
             desc="PC의 음악 앱에서 플레이리스트나 앨범을 엽니다. '재생 누르기'는 앱이 멈춰 있을 때 재생 버튼을 대신 "
                  "누르는 것이라, 앱에 따라 열린 목록 대신 듣던 곡이 이어서 나올 수도 있어요."),
        item("music.hub", "허브에서 음악 틀기 (유튜브)", "play",
             {"type": "hub_web", "url": "https://www.youtube.com/playlist?list=", "mode": "overlay", "minutes": 120},
             [{"key": "url", "type": "text", "label": "유튜브 · 유튜브 뮤직 영상이나 재생목록 주소"},
              {"key": "mode", "type": "select", "label": "여는 방식", "options": [
                  ["overlay", "덱 위에 창으로"], ["full", "허브 전체 화면"]]},
              {"key": "minutes", "type": "number", "label": "전체 화면일 때 돌아올 시간 (분)"}],
             label="허브 음악", color="red",
             desc="PC가 아니라 네스트 허브 스피커로 바로 재생합니다. 재생목록 주소(list=…)를 넣으면 목록 전체를 틉니다."),
    ]})

    yt_hint = "유튜브 영상 주소는 허브에서 재생되는 형태로 자동으로 바뀝니다."
    cats.append({"id": "hubweb", "name": "허브 웹브라우저", "icon": "globe", "actions": [
        item("hubweb.open", "허브에서 웹페이지 열기", "globe",
             {"type": "hub_web", "url": "https://", "mode": "overlay", "minutes": 30},
             [{"key": "url", "type": "text", "label": "주소"},
              {"key": "mode", "type": "select", "label": "여는 방식", "options": [
                  ["overlay", "덱 위에 창으로 (닫기 버튼으로 돌아옴)"],
                  ["full", "허브 전체 화면 (시간이 지나면 덱으로 돌아옴)"]]},
              {"key": "minutes", "type": "number", "label": "전체 화면일 때 돌아올 시간 (분)"}],
             desc="허브 화면에서 바로 웹페이지를 엽니다. '덱 위에 창으로'는 일부 사이트(구글, 네이버 등)가 "
                  "다른 화면 안에 들어가는 걸 막아서 안 열릴 수 있어요. 그럴 땐 '허브 전체 화면'을 쓰세요. "
                  "전체 화면은 '헤이 구글, 멈춰'라고 해도 덱으로 돌아옵니다. " + yt_hint,
             label="웹"),
        item("hubweb.youtube", "유튜브 영상 틀기", "play",
             {"type": "hub_web", "url": "https://www.youtube.com/watch?v=", "mode": "overlay", "minutes": 30},
             [{"key": "url", "type": "text", "label": "영상 주소"},
              {"key": "mode", "type": "select", "label": "여는 방식", "options": [
                  ["overlay", "덱 위에 창으로"], ["full", "허브 전체 화면"]]}],
             desc=yt_hint, label="유튜브", color="red"),
        item("hubweb.clock", "큰 시계", "clock",
             {"type": "hub_web", "url": "https://time.is/", "mode": "full", "minutes": 60},
             [{"key": "url", "type": "text", "label": "주소"},
              {"key": "minutes", "type": "number", "label": "돌아올 시간 (분)"}], label="시계"),
    ]})

    cats.append({"id": "system", "name": "시스템", "icon": "monitor", "actions": [
        item("system.open", "앱 · 파일 · 폴더 열기", "app", {"type": "open", "target": "", "args": ""},
             [{"key": "target", "type": "text", "label": "경로",
               "hint": "파일 탐색기에서 Shift + 오른쪽 클릭 → '경로로 복사' 해서 붙여 넣으세요."},
              {"key": "args", "type": "text", "label": "추가 인수 (보통 비움)"}], label=""),
        item("system.web", "웹사이트 열기", "globe", {"type": "open", "target": "https://"},
             [{"key": "target", "type": "text", "label": "주소"}], label=""),
        item("system.hotkey", "단축키", "keyboard", {"type": "hotkey", "keys": ""},
             [F_KEYS, F_HOLD, F_FOCUS(), F_RESTORE], label=""),
        item("system.text", "글자 입력", "type", {"type": "text", "text": "", "enter": False},
             [{"key": "text", "type": "textarea", "label": "입력할 글자"},
              {"key": "enter", "type": "check", "label": "끝에 Enter 누르기"}],
             desc="지금 커서가 있는 곳에 글자를 입력합니다. 한글도 됩니다. 자주 쓰는 인사·명령어에 좋아요.",
             label="글자 입력"),
        item("system.command", "명령 실행", "terminal", {"type": "command", "command": "", "show": False},
             [{"key": "command", "type": "text", "label": "명령 (cmd)"},
              {"key": "show", "type": "check", "label": "콘솔 창 보이기"}], label="명령"),
        item("system.focus", "앱 창 앞으로", "app", {"type": "focus", "focus": ""},
             [{"key": "focus", "type": "app", "label": "앱"}], label="창 전환"),
        item("system.lock", "PC 잠금", "lock", {"type": "system", "op": "lock"}, label="잠금"),
        item("system.sleep", "절전", "moon", {"type": "system", "op": "sleep"}, label="절전"),
        item("system.monitor_off", "모니터 끄기", "monitorOff", {"type": "system", "op": "monitor_off"},
             label="화면 끄기"),
        item("system.snip", "화면 캡처", "scissors", {"type": "hotkey", "keys": "win+shift+s"}, [F_KEYS],
             label="캡처"),
        item("system.desktop", "바탕화면 보기", "monitor", {"type": "hotkey", "keys": "win+d"}, [F_KEYS],
             label="바탕화면"),
        item("system.taskmgr", "작업 관리자", "activity", {"type": "hotkey", "keys": "ctrl+shift+esc"}, [F_KEYS]),
        item("system.clip", "클립보드 기록", "clipboard", {"type": "hotkey", "keys": "win+v"}, [F_KEYS],
             label="클립보드"),
        item("system.emoji", "이모지 창", "smile", {"type": "hotkey", "keys": "win+."}, [F_KEYS], label="이모지"),
        item("system.vd_left", "왼쪽 가상 데스크톱", "arrowLeft", {"type": "hotkey", "keys": "ctrl+win+left"},
             [F_KEYS], label="데스크톱 ←"),
        item("system.vd_right", "오른쪽 가상 데스크톱", "arrowRight", {"type": "hotkey", "keys": "ctrl+win+right"},
             [F_KEYS], label="데스크톱 →"),
        item("system.sound", "소리 설정", "settings", {"type": "open", "target": "ms-settings:sound"},
             label="소리 설정"),
        item("system.mixer", "앱별 볼륨 믹서", "sliders", {"type": "open", "target": "ms-settings:apps-volume"},
             label="볼륨 믹서"),
        item("system.settings", "윈도우 설정", "settings", {"type": "open", "target": "ms-settings:"},
             label="설정"),
    ]})

    # ---- apps ---------------------------------------------------------------
    DC = "#5865f2"
    cats.append({"id": "discord", "name": "Discord", "icon": "headphones", "app": "discord",
                 "installed": bool(installed.get("discord")), "setup": DISCORD_SETUP, "actions": [
        app_keys("discord.mute", "마이크 음소거 전환", "mic", "ctrl+shift+m", "discord.exe", color=DC,
                 desc="디스코드 기본 단축키(Ctrl+Shift+M)를 디스코드 창에 보냈다가 원래 창으로 돌아옵니다. "
                      "게임 중이라면 전역 단축키로 바꾸는 걸 추천해요. " + DISCORD_SETUP, label="디코 마이크"),
        app_keys("discord.deafen", "헤드셋 음소거 전환", "headphones", "ctrl+shift+d", "discord.exe", color=DC,
                 desc="디스코드 기본 단축키(Ctrl+Shift+D). " + DISCORD_SETUP, label="디코 헤드셋"),
        app_keys("discord.screen", "화면 공유 켜기/끄기", "screenShare", "ctrl+alt+shift+f15", "", color=DC,
                 restore=False, label="화면 공유",
                 desc="디스코드 단축키 설정의 '화면 공유 전환(Toggle Screen Share)'에 이 키를 등록해야 동작합니다. "
                      "음성 채널에 들어가 있을 때 지금 하고 있는 게임(앱)을 바로 공유합니다. " + DISCORD_SETUP),
        app_keys("discord.ptt", "푸시투토크", "mic", "ctrl+alt+shift+f16", "", hold=True, color=DC,
                 label="말하기",
                 desc="누르고 있는 동안만 말이 나갑니다. 디스코드 단축키 설정의 '눌러서 말하기(일반)'에 이 키를 "
                      "등록하고, 음성 설정의 입력 모드를 '눌러서 말하기'로 바꾸세요. " + DISCORD_SETUP),
        app_keys("discord.leave", "음성 채널 나가기", "phoneOff", "ctrl+alt+shift+f17", "", color=DC,
                 restore=False, label="통화 나가기",
                 desc="단축키 설정의 '음성 채널 연결 끊기'에 이 키를 등록하세요. " + DISCORD_SETUP),
        app_keys("discord.streamer", "스트리머 모드 전환", "eyeOff", "ctrl+alt+shift+f18", "", color=DC,
                 restore=False, label="스트리머 모드",
                 desc="단축키 설정의 '스트리머 모드 전환'에 이 키를 등록하세요. " + DISCORD_SETUP),
        item("discord.channel", "채널 열기", "hash", {"type": "discord_channel", "link": ""},
             [{"key": "link", "type": "text", "label": "채널 링크",
               "hint": "디스코드에서 채널 오른쪽 클릭 → '링크 복사' 한 주소를 붙여 넣으세요."}],
             label="채널", color=DC),
        item("discord.open", "디스코드 열기", "app",
             {"type": "open", "target": installed.get("discord") or "discord://", "args":
              "--processStart Discord.exe" if str(installed.get("discord") or "").lower().endswith("update.exe") else ""},
             label="Discord", color=DC),
    ]})

    obs_hint = ("OBS → 도구 → WebSocket 서버 설정에서 'WebSocket 서버 사용'을 켜고, 비밀번호를 "
                "Nest Deck 편집 화면의 ⚙ 설정 → OBS 연결에 넣으세요.")
    scene_f = {"key": "scene", "type": "source", "source": "obs_scenes", "label": "장면"}
    input_f = {"key": "input", "type": "source", "source": "obs_inputs", "label": "오디오 소스"}
    source_f = {"key": "item", "type": "source", "source": "obs_sources", "label": "장면 / 소스"}
    cats.append({"id": "obs", "name": "OBS Studio", "icon": "record", "app": "obs",
                 "installed": bool(installed.get("obs")), "setup": obs_hint,
                 "connected": bool(obs_info.get("connected")), "actions": [
        item("obs.record", "녹화 시작/중지", "record", {"type": "obs", "op": "record_toggle"},
             desc="녹화 중이면 버튼이 빨갛게 표시됩니다. " + obs_hint, label="녹화"),
        item("obs.record_pause", "녹화 일시정지", "pause", {"type": "obs", "op": "record_pause"},
             label="녹화 일시정지"),
        item("obs.stream", "방송 시작/중지", "broadcast", {"type": "obs", "op": "stream_toggle"},
             desc="방송 중이면 버튼이 빨갛게 표시됩니다. " + obs_hint, label="방송"),
        item("obs.scene", "장면 전환", "scene", {"type": "obs", "op": "scene", "scene": ""}, [scene_f],
             desc="지금 장면이면 버튼이 파랗게 표시됩니다.", label=""),
        item("obs.mute", "오디오 소스 음소거", "volX", {"type": "obs", "op": "mute", "input": ""}, [input_f],
             label=""),
        item("obs.source", "소스 보이기/숨기기", "eye", {"type": "obs", "op": "source", "item": ""}, [source_f],
             label=""),
        item("obs.replay_save", "리플레이 저장", "rewind", {"type": "obs", "op": "replay_save"},
             desc="리플레이 버퍼가 켜져 있어야 합니다.", label="리플레이 저장"),
        item("obs.replay", "리플레이 버퍼 켜기/끄기", "rewind", {"type": "obs", "op": "replay_toggle"},
             label="리플레이 버퍼"),
        item("obs.vcam", "가상 카메라 켜기/끄기", "camera", {"type": "obs", "op": "vcam_toggle"},
             label="가상 카메라"),
        item("obs.open", "OBS 열기", "app", {"type": "open", "target": installed.get("obs") or "obs64.exe"},
             label="OBS"),
    ]})

    nv_desc = "NVIDIA 앱 오버레이(Alt+Z)의 기본 단축키입니다. 바꿨다면 여기서도 바꾸세요."
    cats.append({"id": "nvidia", "name": "NVIDIA 오버레이", "icon": "zap", "app": "nvidia",
                 "installed": bool(installed.get("nvidia")), "actions": [
        item("nvidia.replay_save", "인스턴트 리플레이 저장", "rewind", {"type": "hotkey", "keys": "alt+f10"},
             [F_KEYS], nv_desc, label="리플레이 저장"),
        item("nvidia.replay", "인스턴트 리플레이 켜기/끄기", "rewind", {"type": "hotkey", "keys": "alt+shift+f10"},
             [F_KEYS], nv_desc, label="리플레이 ON/OFF"),
        item("nvidia.record", "녹화 시작/중지", "record", {"type": "hotkey", "keys": "alt+f9"},
             [F_KEYS], nv_desc, label="녹화"),
        item("nvidia.shot", "스크린샷", "image", {"type": "hotkey", "keys": "alt+f1"}, [F_KEYS], nv_desc,
             label="스크린샷"),
        item("nvidia.overlay", "오버레이 열기", "zap", {"type": "hotkey", "keys": "alt+z"}, [F_KEYS], nv_desc,
             label="오버레이"),
    ]})

    cats.append({"id": "xbox", "name": "Xbox Game Bar", "icon": "gamepad",
                 "actions": [
        item("xbox.open", "게임 바 열기", "gamepad", {"type": "hotkey", "keys": "win+g"}, [F_KEYS],
             label="게임 바"),
        item("xbox.record", "녹화 시작/중지", "record", {"type": "hotkey", "keys": "win+alt+r"}, [F_KEYS],
             label="녹화"),
        item("xbox.clip", "방금 장면 녹화", "rewind", {"type": "hotkey", "keys": "win+alt+g"}, [F_KEYS],
             desc="게임 바 설정의 '지난 기록 녹화'가 켜져 있어야 합니다.", label="방금 장면"),
        item("xbox.shot", "스크린샷", "image", {"type": "hotkey", "keys": "win+alt+printscreen"}, [F_KEYS],
             label="스크린샷"),
        item("xbox.mic", "녹화 중 마이크 켜기/끄기", "mic", {"type": "hotkey", "keys": "win+alt+m"}, [F_KEYS],
             label="녹화 마이크"),
    ]})

    zoom_desc = ("줌 창에 단축키를 보냈다가 돌아옵니다. 줌 설정 → 키보드 단축키에서 '전역 단축키 사용'을 켜면 "
                 "'이 앱 창으로 보내기'를 비워도 됩니다.")
    cats.append({"id": "zoom", "name": "Zoom", "icon": "video", "app": "zoom",
                 "installed": bool(installed.get("zoom")), "actions": [
        app_keys("zoom.mic", "마이크 켜기/끄기", "mic", "alt+a", "zoom.exe", zoom_desc, label="줌 마이크"),
        app_keys("zoom.video", "비디오 켜기/끄기", "video", "alt+v", "zoom.exe", zoom_desc, label="줌 비디오"),
        app_keys("zoom.share", "화면 공유", "screenShare", "alt+shift+s", "zoom.exe", zoom_desc,
                 label="줌 화면 공유"),
        app_keys("zoom.record", "녹화", "record", "alt+r", "zoom.exe", zoom_desc, label="줌 녹화"),
        app_keys("zoom.leave", "회의 나가기", "phoneOff", "alt+q", "zoom.exe", zoom_desc, label="회의 나가기"),
    ]})

    teams = "ms-teams.exe,teams.exe"
    teams_desc = "팀즈 창에 단축키를 보냈다가 돌아옵니다."
    cats.append({"id": "teams", "name": "Microsoft Teams", "icon": "users", "app": "teams",
                 "installed": bool(installed.get("teams")), "actions": [
        app_keys("teams.mic", "마이크 켜기/끄기", "mic", "ctrl+shift+m", teams, teams_desc, label="팀즈 마이크"),
        app_keys("teams.video", "카메라 켜기/끄기", "video", "ctrl+shift+o", teams, teams_desc, label="팀즈 카메라"),
        app_keys("teams.share", "화면 공유", "screenShare", "ctrl+shift+e", teams, teams_desc,
                 label="팀즈 화면 공유"),
        app_keys("teams.hand", "손 들기", "hand", "ctrl+shift+k", teams, teams_desc, label="손 들기"),
        app_keys("teams.leave", "통화 나가기", "phoneOff", "ctrl+shift+h", teams, teams_desc, label="통화 나가기"),
    ]})

    for key, name, exe in (("chrome", "Chrome", "chrome.exe"), ("edge", "Edge", "msedge.exe")):
        path = installed.get(key) or exe
        cats.append({"id": key, "name": name, "icon": "globe", "app": key, "installed": bool(installed.get(key)),
                     "actions": [
            item(f"{key}.site", "사이트를 이 브라우저로 열기", "globe", {"type": "open", "target": path, "args": "https://"},
                 [{"key": "args", "type": "text", "label": "주소"}], label=""),
            item(f"{key}.private", "시크릿 창", "eyeOff",
                 {"type": "open", "target": path, "args": "--incognito" if key == "chrome" else "--inprivate"},
                 label="시크릿 창"),
            item(f"{key}.window", "새 창", "app", {"type": "open", "target": path, "args": "--new-window"},
                 label=f"{name} 새 창"),
        ]})

    cats.append({"id": "spotify", "name": "Spotify", "icon": "music", "app": "spotify",
                 "installed": bool(installed.get("spotify")), "actions": [
        item("spotify.open", "스포티파이 열기", "music",
             {"type": "open", "target": installed.get("spotify") or "spotify:"}, label="Spotify"),
        item("spotify.play", "재생 / 일시정지", "playPause", {"type": "media", "key": "play_pause"}),
        item("spotify.next", "다음 곡", "next", {"type": "media", "key": "next"}),
        item("spotify.prev", "이전 곡", "prev", {"type": "media", "key": "prev"}),
    ]})

    steam_actions = [
        item("steam.open", "스팀 열기", "gamepad", {"type": "open", "target": "steam://open/main"}, label="Steam"),
        item("steam.library", "라이브러리", "layers", {"type": "open", "target": "steam://open/games"},
             label="라이브러리"),
        item("steam.friends", "친구 목록", "users", {"type": "open", "target": "steam://open/friends"},
             label="친구"),
        item("steam.bigpicture", "Big Picture", "monitor", {"type": "open", "target": "steam://open/bigpicture"},
             label="Big Picture"),
    ]
    for g in games:
        steam_actions.append(item(f"steam.game.{g['appid']}", g["name"], "steam:" + g["appid"],
                                  {"type": "open", "target": f"steam://rungameid/{g['appid']}"},
                                  label=g["name"]))
    cats.append({"id": "steam", "name": f"Steam 게임 ({len(games)})" if games else "Steam", "icon": "gamepad",
                 "app": "steam", "installed": bool(installed.get("steam")), "actions": steam_actions})

    cats.append({"id": "apps", "name": f"설치된 앱 ({len(start_menu)})", "icon": "app", "installed": True,
                 "actions": [item("app." + a["name"], a["name"], "auto:" + a["target"],
                                  {"type": "open", "target": a["target"]}, label=a["name"])
                             for a in start_menu]})

    # installed apps first (keeping the built-in groups at the top)
    builtin = [c for c in cats if "app" not in c]
    apps = [c for c in cats if "app" in c]
    apps.sort(key=lambda c: (not c.get("installed"), c["name"].lower()))
    return builtin[:8] + apps + builtin[8:]


# ----------------------------------------------------------------------------
class Library:
    """Scans once in the background; rescans on request."""

    def __init__(self) -> None:
        self.start_menu: list[dict] = []
        self.games: list[dict] = []
        self.installed: dict = {}
        self.scanned_at = 0.0
        self.lock = threading.Lock()
        self.ready = threading.Event()

    def scan(self) -> None:
        with self.lock:
            t = time.time()
            start_menu = scan_start_menu()
            installed = detect(start_menu)
            games = steam_games()
            self.start_menu, self.installed, self.games = start_menu, installed, games
            self.scanned_at = time.time()
            self.ready.set()
            print(time.strftime("[%H:%M:%S]"),
                  f"앱 {len(start_menu)}개, 스팀 게임 {len(games)}개 찾음 "
                  f"({', '.join(k for k, v in installed.items() if v) or '연동 앱 없음'}) "
                  f"- {time.time() - t:.1f}초", flush=True)

    def scan_async(self) -> None:
        threading.Thread(target=self.scan, name="app-scan", daemon=True).start()

    def catalog(self, obs_info: dict) -> list[dict]:
        self.ready.wait(30)
        return build_catalog(self.start_menu, self.installed, self.games, obs_info)
