"""System resources for monitor keys: CPU, RAM, GPU (NVIDIA), network, disk."""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time

try:
    import psutil
except Exception:  # not installed yet
    psutil = None

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class SysMon:
    def __init__(self) -> None:
        self.values: dict = {}
        self.nvsmi = shutil.which("nvidia-smi") or (
            r"C:\Windows\System32\nvidia-smi.exe" if os.path.exists(r"C:\Windows\System32\nvidia-smi.exe") else None)
        self._net = None

    def _gpu(self) -> dict:
        if not self.nvsmi:
            return {}
        try:
            out = subprocess.run(
                [self.nvsmi, "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total,name",
                 "--format=csv,noheader,nounits"],
                capture_output=True, timeout=4, creationflags=NO_WINDOW).stdout.decode("utf-8", "replace")
            first = out.strip().splitlines()[0]
            util, temp, used, total, name = [x.strip() for x in first.split(",", 4)]
            return {"gpu": float(util), "gpu_temp": float(temp), "vram_used": float(used) / 1024,
                    "vram_total": float(total) / 1024, "vram": 100 * float(used) / max(1.0, float(total)),
                    "gpu_name": name}
        except Exception:
            return {}

    def sample(self) -> None:
        v: dict = {"t": time.time()}
        if psutil is not None:
            v["cpu"] = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            v["ram"] = mem.percent
            v["ram_used"] = (mem.total - mem.available) / 2**30
            v["ram_total"] = mem.total / 2**30
            try:
                disk = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/")
                v["disk"] = disk.percent
                v["disk_free"] = disk.free / 2**30
            except Exception:
                pass
            net = psutil.net_io_counters()
            now = time.time()
            if self._net:
                t0, sent0, recv0 = self._net
                dt = max(0.2, now - t0)
                v["net_up"] = max(0, net.bytes_sent - sent0) / dt
                v["net_down"] = max(0, net.bytes_recv - recv0) / dt
            self._net = (now, net.bytes_sent, net.bytes_recv)
        v.update(self._gpu())
        self.values = v

    def _loop(self) -> None:
        if psutil is not None:
            psutil.cpu_percent(interval=None)  # first call primes the counter
        while True:
            try:
                self.sample()
            except Exception:
                pass
            time.sleep(1.0)

    def start(self) -> None:
        threading.Thread(target=self._loop, name="sysmon", daemon=True).start()
