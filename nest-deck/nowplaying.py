"""What's playing on the PC (Spotify, YouTube in a browser, the Media Player ...).

Uses Windows' own media session list (the one behind the volume flyout), so any
app that shows up there works. Needs the `winrt-Windows.Media.Control` packages;
without them the widget just says it isn't available.
"""

from __future__ import annotations

import asyncio
import datetime
import hashlib
import sys
import threading
import time

IS_WIN = sys.platform == "win32"

APP_NAMES = {
    "spotify": "Spotify", "chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox",
    "zunemusic": "미디어 플레이어", "microsoft.media": "미디어 플레이어", "vlc": "VLC",
    "music.ui": "그루브", "melon": "멜론", "genie": "지니", "bugs": "벅스", "whale": "웨일",
    "potplayer": "팟플레이어", "youtube": "YouTube Music", "applemusic": "Apple Music", "tidal": "TIDAL",
}


def app_name(aumid: str) -> str:
    low = (aumid or "").lower()
    for key, name in APP_NAMES.items():
        if key in low:
            return name
    tail = low.split("!")[-1].split("\\")[-1].replace(".exe", "")
    return tail[:1].upper() + tail[1:] if tail else ""


class NowPlaying:
    EVERY = 1.5

    def __init__(self) -> None:
        self.state: dict = {"available": False, "reason": "준비 중"}
        self.art: bytes | None = None
        self.art_type = "image/jpeg"
        self._art_key = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.manager = None
        self._fake = {"playing": True, "shuffle": False, "repeat": 0, "t0": time.time(), "pos0": 0.0, "n": 1}

    def start(self) -> None:
        threading.Thread(target=self._run, name="nowplaying", daemon=True).start()

    # -- non-Windows: a fake track so the screens can be tried out ----------------
    def _fake_pos(self) -> float:
        f = self._fake
        return (f["pos0"] + (time.time() - f["t0"] if f["playing"] else 0)) % 214

    def _fake_state(self) -> None:
        f = self._fake
        self.state = {"available": True, "title": f"테스트 곡 {f['n']} (Windows에서는 실제 곡)", "artist": "Nest Deck",
                      "album": "", "app": "Spotify", "playing": f["playing"], "pos": round(self._fake_pos(), 1),
                      "dur": 214.0, "art": 0, "shuffle": f["shuffle"], "repeat": f["repeat"],
                      "can": {"next": True, "prev": True, "seek": True, "shuffle": True, "repeat": True}}

    def _fake_loop(self) -> None:
        while True:
            self._fake_state()
            time.sleep(self.EVERY)

    def _fake_control(self, op: str, value=None) -> None:
        f = self._fake
        pos = self._fake_pos()
        if op in ("play_pause", "play", "pause"):
            playing = not f["playing"] if op == "play_pause" else op == "play"
            f.update(playing=playing, pos0=pos, t0=time.time())
        elif op in ("next", "prev"):
            f.update(n=max(1, f["n"] + (1 if op == "next" else -1)), pos0=0.0, t0=time.time())
        elif op == "shuffle":
            f["shuffle"] = not f["shuffle"]
        elif op == "repeat":
            f["repeat"] = (f["repeat"] + 1) % 3
        elif op == "seek":
            f.update(pos0=max(0.0, min(213.0, float(value))), t0=time.time())
        elif op == "skip":
            f.update(pos0=max(0.0, min(213.0, pos + float(value))), t0=time.time())
        print(f"[fake] 음악: {op} {'' if value is None else value}".rstrip())
        self._fake_state()

    # -- control the playing app ----------------------------------------------------
    def control(self, op: str, value=None) -> bool:
        """play_pause / play / pause / next / prev / shuffle / repeat / seek (seconds) / skip (+-seconds).
        Returns False if Windows' media session couldn't do it (the caller can fall back to media keys)."""
        if not IS_WIN:
            self._fake_control(op, value)
            return True
        if self.loop is None:
            return False
        fut = asyncio.run_coroutine_threadsafe(self._control(op, value), self.loop)
        try:
            return bool(fut.result(5))
        except Exception:
            return False

    async def _control(self, op: str, value) -> bool:
        if self.manager is None:
            return False
        s = self.manager.get_current_session()
        if s is None:
            return False
        if op == "play_pause":
            ok = await s.try_toggle_play_pause_async()
        elif op == "play":
            ok = await s.try_play_async()
        elif op == "pause":
            ok = await s.try_pause_async()
        elif op == "next":
            ok = await s.try_skip_next_async()
        elif op == "prev":
            ok = await s.try_skip_previous_async()
        elif op == "shuffle":
            info = s.get_playback_info()
            ok = await s.try_change_shuffle_active_async(not bool(info and info.is_shuffle_active))
        elif op == "repeat":
            from winrt.windows.media import MediaPlaybackAutoRepeatMode as Mode
            info = s.get_playback_info()
            cur = int(info.auto_repeat_mode) if info and info.auto_repeat_mode is not None else 0
            # off -> whole list -> one song -> off
            nxt = {0: Mode.LIST, 2: Mode.TRACK, 1: Mode.NONE}.get(cur, Mode.NONE)
            ok = await s.try_change_auto_repeat_mode_async(nxt)
        elif op in ("seek", "skip"):
            target = float(value or 0)
            if op == "skip":
                target += float(self.state.get("pos") or 0)
            tl = s.get_timeline_properties()
            target = max(0.0, target) + tl.start_time.total_seconds()
            ok = await s.try_change_playback_position_async(int(target * 10_000_000))
        else:
            return False
        self._wake = True
        return bool(ok)

    def _run(self) -> None:
        if not IS_WIN:
            return self._fake_loop()
        try:
            from winrt.windows.media.control import (  # noqa: F401
                GlobalSystemMediaTransportControlsSessionManager as Manager,
            )
        except Exception:
            self.state = {"available": False,
                          "reason": "start.bat 를 다시 실행해 필요한 패키지를 설치하세요 (winrt)"}
            return
        asyncio.run(self._loop())

    async def _loop(self) -> None:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
        )
        self.loop = asyncio.get_running_loop()
        manager = None
        while True:
            try:
                if manager is None:
                    manager = self.manager = await Manager.request_async()
                session = manager.get_current_session()
                if session is None:
                    self.state = {"available": True, "title": "", "playing": False}
                    self.art, self._art_key = None, None
                else:
                    props = await session.try_get_media_properties_async()
                    info = session.get_playback_info()
                    playing = info is not None and info.playback_status == Status.PLAYING
                    pos = dur = None
                    try:
                        tl = session.get_timeline_properties()
                        dur = tl.end_time.total_seconds() - tl.start_time.total_seconds()
                        pos = tl.position.total_seconds()
                        if playing and tl.last_updated_time:
                            now = datetime.datetime.now(datetime.timezone.utc)
                            upd = tl.last_updated_time
                            if upd.tzinfo is None:
                                upd = upd.replace(tzinfo=datetime.timezone.utc)
                            lag = (now - upd).total_seconds()
                            if 0 < lag < 3600:
                                pos += lag
                        if not dur or dur <= 0:
                            pos = dur = None
                        else:
                            pos = max(0.0, min(pos, dur))
                    except Exception:
                        pos = dur = None
                    title = (props.title if props else "") or ""
                    artist = (props.artist if props else "") or ""
                    key = (title, artist, props.album_title if props else "")
                    if key != self._art_key:
                        self._art_key = key
                        self.art = await self._thumbnail(props)
                    shuffle = repeat = None
                    can = {}
                    if info is not None:
                        try:
                            shuffle = info.is_shuffle_active
                            repeat = int(info.auto_repeat_mode) if info.auto_repeat_mode is not None else None
                            c = info.controls
                            can = {"next": c.is_next_enabled, "prev": c.is_previous_enabled,
                                   "seek": c.is_playback_position_enabled, "shuffle": c.is_shuffle_enabled,
                                   "repeat": c.is_repeat_enabled}
                        except Exception:
                            pass
                    self.state = {
                        "shuffle": shuffle, "repeat": repeat, "can": can,
                        "available": True, "title": title, "artist": artist,
                        "album": (props.album_title if props else "") or "",
                        "app": app_name(session.source_app_user_model_id), "playing": playing,
                        "pos": round(pos, 1) if pos is not None else None,
                        "dur": round(dur, 1) if dur is not None else None,
                        "art": int(hashlib.sha1(self.art).hexdigest()[:8], 16) if self.art else 0,
                    }
            except Exception as exc:
                manager = self.manager = None
                self.state = {"available": False, "reason": f"재생 정보를 못 읽었어요: {exc}"}
                await asyncio.sleep(5)
            # sleep, but come back sooner right after a button press
            for _ in range(int(self.EVERY / 0.25)):
                if getattr(self, "_wake", False):
                    self._wake = False
                    await asyncio.sleep(0.35)
                    break
                await asyncio.sleep(0.25)

    @staticmethod
    async def _thumbnail(props) -> bytes | None:
        try:
            ref = props.thumbnail if props else None
            if ref is None:
                return None
            from winrt.windows.storage.streams import Buffer, InputStreamOptions
            stream = await ref.open_read_async()
            size = int(stream.size)
            if not size or size > 5_000_000:
                return None
            buf = Buffer(size)
            await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
            data = bytes(memoryview(buf))[: buf.length]
            return data or None
        except Exception:
            return None
