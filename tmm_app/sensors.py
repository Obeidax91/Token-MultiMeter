"""Liest Strom, Temperatur und Takt im Sekundentakt.

NVIDIA: nvidia-smi (Linux/Windows) · Apple Silicon: powermetrics (braucht Admin)
AMD unter Linux: sysfs · sonst: nur Speicher, Strom gilt als "nicht messbar".
"""
import os
import re
import shutil
import subprocess
import threading
import time

from . import systeminfo


class Backend:
    name = "keine"
    measures = []  # z. B. ["power", "temp", "clock"]

    def start(self):
        pass

    def latest(self):
        return {}

    def stop(self):
        pass


class NvidiaBackend(Backend):
    name = "nvidia-smi"
    measures = ["power", "temp", "clock", "util"]

    def __init__(self):
        self._data = {}
        self._proc = None
        self._lock = threading.Lock()

    def start(self):
        cmd = ["nvidia-smi", "--query-gpu=index,temperature.gpu,clocks.sm,power.draw,"
               "utilization.gpu,memory.used", "--format=csv,noheader,nounits", "-lms", "1000"]
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      text=True, bufsize=1, **systeminfo.NO_WINDOW)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        gpus = {}
        for line in self._proc.stdout:
            p = [x.strip() for x in line.split(",")]
            if len(p) < 6:
                continue
            num = lambda x: float(x) if re.fullmatch(r"[\d.]+", x) else None
            idx = int(p[0])
            if idx in gpus:  # neue Runde beginnt
                self._publish(gpus)
                gpus = {}
            gpus[idx] = {"index": idx, "temp_c": num(p[1]), "clock_mhz": num(p[2]),
                         "power_w": num(p[3]), "util": num(p[4]), "mem_mb": num(p[5])}
            if len(gpus) == self.count:
                self._publish(gpus)
                gpus = {}

    count = 1

    def _publish(self, gpus):
        g = list(gpus.values())
        vals = lambda k: [x[k] for x in g if x[k] is not None]
        with self._lock:
            self._data = {
                "power_w": round(sum(vals("power_w")), 1) if vals("power_w") else None,
                "temp_c": max(vals("temp_c")) if vals("temp_c") else None,
                "clock_mhz": round(sum(vals("clock_mhz")) / len(vals("clock_mhz"))) if vals("clock_mhz") else None,
                "util": round(sum(vals("util")) / len(vals("util"))) if vals("util") else None,
                "gpus": g, "_t": time.time()}

    def latest(self):
        with self._lock:
            return dict(self._data)

    def stop(self):
        if self._proc:
            self._proc.terminate()


class MacBackend(Backend):
    name = "powermetrics"
    measures = ["power", "clock", "thermal"]

    def __init__(self, password=None):
        self.password = password
        self._data = {}
        self._proc = None
        self.error = None

    @staticmethod
    def needs_password():
        r = subprocess.run(["sudo", "-n", "true"], capture_output=True, stdin=subprocess.DEVNULL)
        return r.returncode != 0

    def start(self):
        cmd = ["sudo", "-S", "-p", "", "powermetrics", "--samplers",
               "cpu_power,gpu_power,thermal", "-i", "1000"]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True, bufsize=1)
        if self.password is not None:
            self._proc.stdin.write(self.password + "\n")
            self._proc.stdin.flush()
        self.password = None  # nicht im Speicher behalten
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._err, daemon=True).start()

    def _err(self):
        for line in self._proc.stderr:
            if "Sorry" in line or "incorrect" in line.lower():
                self.error = "wrong_password"

    def _read(self):
        cur = {}
        for line in self._proc.stdout:
            m = re.search(r"^(CPU|GPU|ANE) Power:\s*([\d.]+)\s*mW", line)
            if m:
                cur[m.group(1).lower() + "_power_w"] = float(m.group(2)) / 1000
            m = re.search(r"GPU HW active frequency:\s*([\d.]+)\s*MHz", line)
            if m:
                cur["clock_mhz"] = float(m.group(1))
            m = re.search(r"Current pressure level:\s*(\w+)", line)
            if m:
                cur["thermal"] = m.group(1)
            m = re.search(r"Combined Power.*?:\s*([\d.]+)\s*mW", line)
            if m:
                cur["power_w"] = round(float(m.group(1)) / 1000, 2)
                cur["_t"] = time.time()
                self._data = cur
                cur = {"thermal": cur.get("thermal")}

    def latest(self):
        return dict(self._data)

    def stop(self):
        if self._proc:
            self._proc.terminate()


class AmdBackend(Backend):
    name = "sysfs (AMD)"
    measures = ["power", "temp"]

    def __init__(self, paths):
        self.paths = paths

    def latest(self):
        p_sum, temps = 0.0, []
        for h in self.paths:
            for f, kind in (("power1_average", "p"), ("power1_input", "p"), ("temp1_input", "t")):
                try:
                    v = int(open(os.path.join(h, f)).read())
                except (OSError, ValueError):
                    continue
                if kind == "p":
                    p_sum += v / 1e6
                    break
                temps.append(v / 1000)
        return {"power_w": round(p_sum, 1) if p_sum else None,
                "temp_c": max(temps) if temps else None, "_t": time.time()}


class DemoBackend(Backend):
    """Nur zum Ausprobieren ohne passende Hardware (PRUEFSTAND_DEMO=dell oder mac)."""
    name = "Demo"
    measures = ["power", "temp", "clock"]

    def __init__(self, kind):
        import random
        self.r = random
        self.kind = kind
        self.temp = 45.0
        self.phase = ""

    def latest(self):
        busy = self.phase.startswith(("antwortet", "Dauerlast", "kurze", "langer", "eigene"))
        idle_loaded = self.phase in ("geladen, wartet", "laden")
        if self.kind == "mac":
            p = 12.5 if busy else (0.1 if not idle_loaded else 0.08)
            self.temp += ((78 if busy else 50) - self.temp) * 0.03
            return {"power_w": round(p * self.r.uniform(0.9, 1.1), 2), "clock_mhz": 1400 if busy else 400,
                    "thermal": "Nominal" if self.temp < 70 else "Heavy", "_t": time.time()}
        p = 150 if busy else (56 if idle_loaded else 13)
        self.temp += ((90 if busy else 45) - self.temp) * 0.02
        clock = 1650 - max(0, self.temp - 80) * 40 if busy else 300
        return {"power_w": round(p * self.r.uniform(0.94, 1.06), 1), "temp_c": round(self.temp),
                "clock_mhz": round(clock), "_t": time.time()}


def pick_backend(mac_password=None):
    if os.environ.get("PRUEFSTAND_DEMO"):
        return DemoBackend(os.environ["PRUEFSTAND_DEMO"])
    if shutil.which("nvidia-smi") and systeminfo.nvidia_gpus():
        b = NvidiaBackend()
        b.count = len(systeminfo.nvidia_gpus())
        return b
    if systeminfo.SYSTEM == "Darwin" and shutil.which("powermetrics"):
        return MacBackend(mac_password)
    amd = systeminfo.amd_gpu_hwmon()
    if amd:
        return AmdBackend(amd)
    return Backend()


class Sampler:
    """Sammelt jede Sekunde einen Messpunkt und ruft on_sample(dict) auf."""

    def __init__(self, backend, on_sample, phase_getter=lambda: "", interval=1.0):
        self.backend = backend
        self.on_sample = on_sample
        self.phase_getter = phase_getter
        self.interval = interval
        self._stop = threading.Event()
        self.t0 = None

    def start(self):
        self.backend.start()
        self.t0 = self.t0 or time.time()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        mem, last_mem = {}, 0
        while not self._stop.is_set():
            now = time.time()
            if now - last_mem > 5:
                mem, last_mem = systeminfo.memory(), now
            if isinstance(self.backend, DemoBackend):
                self.backend.phase = self.phase_getter()
            s = {k: v for k, v in self.backend.latest().items() if not k.startswith("_")}
            s.update({"t": round(now - self.t0, 1), "phase": self.phase_getter(),
                      "ram_free_gb": mem.get("ram_free_gb"),
                      "swap_used_gb": mem.get("swap_used_gb")})
            self.on_sample(s)
            self._stop.wait(self.interval)

    def stop(self):
        self._stop.set()
        self.backend.stop()
