"""Weather and fine dust for the hub, from Open-Meteo (free, no API key).

The PC fetches it (the hub only talks to the PC) every 10 minutes, or right away
when the place in the settings changes.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "NestDeck/1.0 (home dashboard)"}
FORECAST = "https://api.open-meteo.com/v1/forecast"
AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
GEO_OSM = "https://nominatim.openstreetmap.org/search"
GEO_OM = "https://geocoding-api.open-meteo.com/v1/search"

DEFAULT = {"place": "서울", "lat": 37.5665, "lon": 126.978, "units": "c"}


def _get(url: str, params: dict, timeout: float = 12) -> dict | list:
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def search(query: str) -> list[dict]:
    """Places matching `query` (Korean names work: 서울, 해운대구, 판교동 ...)."""
    query = (query or "").strip()
    if not query:
        return []
    out: list[dict] = []
    try:
        rows = _get(GEO_OSM, {"q": query, "format": "json", "limit": 10, "accept-language": "ko"})
        # towns and districts first, shops and roads last
        rows.sort(key=lambda r: r.get("class") not in ("boundary", "place"))
        seen = set()
        for r in rows:
            parts = [p.strip() for p in r.get("display_name", "").split(",")]
            parts = [p for p in parts if p and not p.isdigit() and p not in ("대한민국", "South Korea")]
            # "해운대구, 부산광역시" -> "부산광역시 해운대구" (Korean address order)
            label = " ".join(reversed(parts[:4])) if r.get("class") in ("boundary", "place") \
                else f"{parts[0]} ({' '.join(reversed(parts[1:4]))})"
            if label in seen:
                continue
            seen.add(label)
            out.append({"name": r.get("name") or parts[0], "label": label,
                        "lat": round(float(r["lat"]), 4), "lon": round(float(r["lon"]), 4)})
            if len(out) >= 6:
                break
    except Exception:
        pass
    if not out:
        try:
            data = _get(GEO_OM, {"name": query, "count": 6, "language": "ko"})
            for r in data.get("results") or []:
                label = ", ".join(x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x)
                out.append({"name": r["name"], "label": label,
                            "lat": round(r["latitude"], 4), "lon": round(r["longitude"], 4)})
        except Exception:
            pass
    return out


# Korean fine-dust grades (환경부 기준)
def _grade(value, cuts) -> int | None:
    if value is None:
        return None
    for i, cut in enumerate(cuts):
        if value <= cut:
            return i
    return len(cuts)


def pm10_grade(v):
    return _grade(v, (30, 80, 150))


def pm25_grade(v):
    return _grade(v, (15, 35, 75))


class Weather:
    EVERY = 600  # seconds

    def __init__(self, get_settings) -> None:
        self.get_settings = get_settings
        self.data: dict | None = None
        self.error = ""
        self.rev = 0
        self._wake = threading.Event()
        self._key = None

    def settings(self) -> dict:
        s = {**DEFAULT, **(self.get_settings() or {})}
        try:
            s["lat"], s["lon"] = float(s["lat"]), float(s["lon"])
        except (TypeError, ValueError):
            s["lat"], s["lon"] = DEFAULT["lat"], DEFAULT["lon"]
        return s

    def start(self) -> None:
        threading.Thread(target=self._loop, name="weather", daemon=True).start()

    def nudge(self) -> None:
        self._wake.set()

    def _loop(self) -> None:
        while True:
            s = self.settings()
            key = (s["lat"], s["lon"], s["units"])
            try:
                self._fetch(s)
                self._key = key
                wait = self.EVERY
            except Exception as exc:
                self.error = f"날씨를 못 가져왔어요: {exc}"
                wait = 60
            # wake early when the place changes
            deadline = time.time() + wait
            while time.time() < deadline:
                self._wake.wait(5)
                if self._wake.is_set():
                    self._wake.clear()
                    s2 = self.settings()
                    if (s2["lat"], s2["lon"], s2["units"]) != self._key:
                        break

    def _fetch(self, s: dict) -> None:
        f = s.get("units") == "f"
        w = _get(FORECAST, {
            "latitude": s["lat"], "longitude": s["lon"], "timezone": "auto", "forecast_days": 7,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,"
                       "wind_speed_10m,is_day,precipitation",
            "hourly": "temperature_2m,weather_code,precipitation_probability,is_day",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                     "precipitation_probability_max,sunrise,sunset,uv_index_max",
            "temperature_unit": "fahrenheit" if f else "celsius",
            "wind_speed_unit": "ms",
        })
        cur = w.get("current") or {}
        now_local = cur.get("time", "")[:13]  # "2026-12-10T21"
        h = w.get("hourly") or {}
        times = h.get("time") or []
        start = next((i for i, t in enumerate(times) if t[:13] >= now_local), 0)
        hourly = []
        for i in range(start, min(start + 24, len(times))):
            hourly.append({"t": times[i][11:13], "temp": h["temperature_2m"][i], "code": h["weather_code"][i],
                           "pop": (h.get("precipitation_probability") or [None] * len(times))[i],
                           "day": (h.get("is_day") or [1] * len(times))[i]})
        d = w.get("daily") or {}
        daily = []
        for i, date in enumerate(d.get("time") or []):
            daily.append({"date": date, "code": d["weather_code"][i], "max": d["temperature_2m_max"][i],
                          "min": d["temperature_2m_min"][i],
                          "pop": (d.get("precipitation_probability_max") or [None] * 7)[i],
                          "sunrise": (d.get("sunrise") or [""] * 7)[i][11:16],
                          "sunset": (d.get("sunset") or [""] * 7)[i][11:16],
                          "uv": (d.get("uv_index_max") or [None] * 7)[i]})
        air = None
        try:
            a = _get(AIR, {"latitude": s["lat"], "longitude": s["lon"], "timezone": "auto",
                           "current": "pm10,pm2_5"})
            ac = a.get("current") or {}
            pm10, pm25 = ac.get("pm10"), ac.get("pm2_5")
            air = {"pm10": pm10, "pm25": pm25, "g10": pm10_grade(pm10), "g25": pm25_grade(pm25)}
            air["grade"] = max(g for g in (air["g10"], air["g25"], -1) if g is not None)
            if air["grade"] < 0:
                air = None
        except Exception:
            pass
        self.data = {
            "place": s.get("place") or "",
            "units": "F" if f else "C",
            "updated": time.time(),
            "current": {"temp": cur.get("temperature_2m"), "feels": cur.get("apparent_temperature"),
                        "humidity": cur.get("relative_humidity_2m"), "code": cur.get("weather_code"),
                        "wind": cur.get("wind_speed_10m"), "day": cur.get("is_day", 1),
                        "precip": cur.get("precipitation")},
            "hourly": hourly,
            "daily": daily,
            "air": air,
        }
        self.error = ""
        self.rev += 1

    def info(self) -> dict:
        return {"rev": self.rev, "error": self.error, "data": self.data}
