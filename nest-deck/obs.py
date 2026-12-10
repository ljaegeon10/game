"""OBS Studio over obs-websocket 5 (built into OBS 28+).

Keeps one connection, polls the state the deck shows (recording, streaming,
current scene, mutes, source visibility) and runs the OBS actions.
"""

from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
import uuid

try:
    import websocket  # websocket-client
except Exception:  # not installed
    websocket = None


def _b64sha(data: str) -> str:
    return base64.b64encode(hashlib.sha256(data.encode("utf-8")).digest()).decode("ascii")


class OBS:
    POLL = 1.5
    LISTS_EVERY = 10

    def __init__(self, get_settings, get_watch) -> None:
        self.get_settings = get_settings  # -> {"enabled", "host", "port", "password"}
        self.get_watch = get_watch        # -> (set of input names, set of "scene::source")
        self.ws = None
        self.lock = threading.RLock()
        self.wake = threading.Event()
        self.state: dict = {"connected": False, "error": ""}
        self.lists: dict = {"scenes": [], "inputs": [], "sources": []}
        self._lists_at = 0.0
        self._key = None

    # -- connection -----------------------------------------------------------
    def _settings(self) -> dict:
        s = dict(self.get_settings() or {})
        s.setdefault("enabled", True)
        s.setdefault("host", "localhost")
        s.setdefault("port", 4455)
        s.setdefault("password", "")
        return s

    def _close(self) -> None:
        with self.lock:
            if self.ws is not None:
                try:
                    self.ws.close()
                except Exception:
                    pass
            self.ws = None

    def _connect(self, s: dict) -> None:
        if websocket is None:
            raise RuntimeError("websocket-client 패키지가 없습니다 (start.bat 을 다시 실행하세요)")
        url = f"ws://{s['host']}:{int(s['port'])}"
        try:
            ws = websocket.create_connection(url, timeout=3)
        except Exception:
            raise RuntimeError("OBS 가 꺼져 있거나 WebSocket 서버가 꺼져 있음") from None
        try:
            hello = json.loads(ws.recv())
            if hello.get("op") != 0:
                raise RuntimeError("OBS WebSocket 응답이 이상합니다")
            ident: dict = {"rpcVersion": 1, "eventSubscriptions": 0}
            auth = hello["d"].get("authentication")
            if auth:
                if not s["password"]:
                    raise RuntimeError("OBS WebSocket 비밀번호를 넣어 주세요")
                secret = _b64sha(s["password"] + auth["salt"])
                ident["authentication"] = _b64sha(secret + auth["challenge"])
            ws.send(json.dumps({"op": 1, "d": ident}))
            try:
                reply = json.loads(ws.recv())
            except Exception:
                raise RuntimeError("OBS WebSocket 비밀번호가 맞지 않습니다") from None
            if reply.get("op") != 2:
                raise RuntimeError("OBS 연결을 거절당했습니다")
        except Exception:
            ws.close()
            raise
        with self.lock:
            self.ws = ws
        self._lists_at = 0

    def request(self, kind: str, data: dict | None = None) -> dict:
        with self.lock:
            if self.ws is None:
                raise RuntimeError("OBS 에 연결되어 있지 않습니다")
            rid = uuid.uuid4().hex
            msg = {"op": 6, "d": {"requestType": kind, "requestId": rid}}
            if data:
                msg["d"]["requestData"] = data
            try:
                self.ws.send(json.dumps(msg))
                while True:
                    reply = json.loads(self.ws.recv())
                    if reply.get("op") == 7 and reply["d"].get("requestId") == rid:
                        break
            except Exception:
                self._close()
                self.state = {"connected": False, "error": "OBS 연결이 끊겼습니다"}
                raise RuntimeError("OBS 연결이 끊겼습니다") from None
            status = reply["d"].get("requestStatus", {})
            if not status.get("result"):
                raise RuntimeError(status.get("comment") or f"OBS 요청 실패 ({status.get('code')})")
            return reply["d"].get("responseData") or {}

    def _try(self, kind: str, data: dict | None = None, default=None):
        try:
            return self.request(kind, data)
        except RuntimeError:
            if self.ws is None:
                raise
            return default

    # -- polling --------------------------------------------------------------
    def _refresh_lists(self) -> None:
        scenes = [s["sceneName"] for s in reversed(self.request("GetSceneList").get("scenes", []))]
        inputs = [i["inputName"] for i in self.request("GetInputList").get("inputs", [])]
        sources = []
        for scene in scenes:
            items = (self._try("GetSceneItemList", {"sceneName": scene}) or {}).get("sceneItems", [])
            sources += [f"{scene}::{it['sourceName']}" for it in items]
        self.lists = {"scenes": scenes, "inputs": inputs, "sources": sources}
        self._lists_at = time.time()

    def poll(self) -> None:
        if time.time() - self._lists_at > self.LISTS_EVERY:
            self._refresh_lists()
        rec = self.request("GetRecordStatus")
        stream = self.request("GetStreamStatus")
        scene = self.request("GetCurrentProgramScene")
        replay = self._try("GetReplayBufferStatus") or {}
        vcam = self._try("GetVirtualCamStatus") or {}
        inputs, items = self.get_watch()
        muted = {}
        for name in inputs:
            r = self._try("GetInputMute", {"inputName": name})
            if r is not None:
                muted[name] = bool(r.get("inputMuted"))
        visible = {}
        for key in items:
            ref = self._item(key, quiet=True)
            if ref:
                r = self._try("GetSceneItemEnabled", ref)
                if r is not None:
                    visible[key] = bool(r.get("sceneItemEnabled"))
        self.state = {
            "connected": True, "error": "",
            "recording": bool(rec.get("outputActive")), "rec_paused": bool(rec.get("outputPaused")),
            "streaming": bool(stream.get("outputActive")),
            "scene": scene.get("sceneName") or scene.get("currentProgramSceneName") or "",
            "replay": bool(replay.get("outputActive")), "vcam": bool(vcam.get("outputActive")),
            "muted": muted, "visible": visible,
        }

    def _loop(self) -> None:
        wait = self.POLL
        while True:
            s = self._settings()
            key = (s["host"], s["port"], s["password"], s["enabled"])
            if key != self._key:
                self._close()
                self._key = key
            if not s["enabled"]:
                self._close()
                self.state = {"connected": False, "error": "꺼짐"}
                wait = 5
            else:
                try:
                    if self.ws is None:
                        self._connect(s)
                    self.poll()
                    wait = self.POLL
                except Exception as exc:
                    self._close()
                    self.state = {"connected": False, "error": str(exc)}
                    wait = 5
            self.wake.wait(wait)
            self.wake.clear()

    def start(self) -> None:
        threading.Thread(target=self._loop, name="obs", daemon=True).start()

    def nudge(self) -> None:
        self._key = None  # reconnect with new settings
        self.wake.set()

    # -- actions --------------------------------------------------------------
    def _item(self, key: str, quiet: bool = False):
        if "::" not in (key or ""):
            if quiet:
                return None
            raise ValueError("장면 / 소스를 골라 주세요")
        scene, source = key.split("::", 1)
        r = self._try("GetSceneItemId", {"sceneName": scene, "sourceName": source})
        if not r:
            if quiet:
                return None
            raise RuntimeError(f"'{scene}' 장면에 '{source}' 소스가 없습니다")
        return {"sceneName": scene, "sceneItemId": r["sceneItemId"]}

    def run(self, action: dict) -> None:
        if self.ws is None:
            raise RuntimeError("OBS 에 연결되어 있지 않습니다: " + (self.state.get("error") or ""))
        op = action.get("op")
        simple = {"record_toggle": "ToggleRecord", "record_pause": "ToggleRecordPause",
                  "stream_toggle": "ToggleStream", "replay_save": "SaveReplayBuffer",
                  "replay_toggle": "ToggleReplayBuffer", "vcam_toggle": "ToggleVirtualCam"}
        if op in simple:
            self.request(simple[op])
        elif op == "scene":
            if not action.get("scene"):
                raise ValueError("장면을 골라 주세요")
            self.request("SetCurrentProgramScene", {"sceneName": action["scene"]})
        elif op == "mute":
            if not action.get("input"):
                raise ValueError("오디오 소스를 골라 주세요")
            self.request("ToggleInputMute", {"inputName": action["input"]})
        elif op == "source":
            ref = self._item(action.get("item", ""))
            on = self.request("GetSceneItemEnabled", ref).get("sceneItemEnabled")
            self.request("SetSceneItemEnabled", {**ref, "sceneItemEnabled": not on})
        else:
            raise ValueError(f"모르는 OBS 동작: {op}")
        try:
            self.poll()
        except Exception:
            pass

    def info(self) -> dict:
        return {**self.state, "lists": self.lists}
