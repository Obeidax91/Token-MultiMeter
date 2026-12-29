"""Erkennt den Rechner: Modell, Prozessor, RAM, Grafik, Speicherlage.

Bewusst ohne Rechner- und Benutzernamen, damit Berichte öffentlich geteilt werden können.
Deliberately without host or user names so reports can be shared publicly.
"""
import os
import platform
import re
import shutil
import subprocess

SYSTEM = platform.system()  # "Linux", "Darwin", "Windows"
# Unter Windows keine schwarzen Konsolenfenster für Hilfsprogramme öffnen
NO_WINDOW = {"creationflags": 0x08000000} if SYSTEM == "Windows" else {}


def _run(cmd, timeout=8):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def nvidia_gpus():
    if not shutil.which("nvidia-smi"):
        return []
    out = _run(["nvidia-smi", "--query-gpu=index,name,memory.total",
                "--format=csv,noheader,nounits"])
    gpus = []
    for line in out.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 3:
            gpus.append({"index": int(parts[0]), "name": parts[1],
                         "vram_gb": round(float(parts[2]) / 1024, 1)})
    return gpus


def amd_gpu_hwmon():
    """Pfade für AMD-Grafikkarten unter Linux (Strom/Temperatur), falls vorhanden."""
    found = []
    base = "/sys/class/drm"
    if not os.path.isdir(base):
        return found
    for card in sorted(os.listdir(base)):
        if not re.fullmatch(r"card\d+", card):
            continue
        dev = os.path.join(base, card, "device")
        if _read(os.path.join(dev, "vendor")) != "0x1002":
            continue
        hw = os.path.join(dev, "hwmon")
        if os.path.isdir(hw):
            for h in os.listdir(hw):
                found.append(os.path.join(hw, h))
    return found


def memory():
    """RAM gesamt/frei und Swap belegt, in GB."""
    total = avail = swap_used = None
    if SYSTEM == "Linux":
        info = {}
        for line in _read("/proc/meminfo").splitlines():
            k, _, v = line.partition(":")
            info[k] = int(v.split()[0]) / 1024 / 1024
        total, avail = info.get("MemTotal"), info.get("MemAvailable")
        if "SwapTotal" in info:
            swap_used = info["SwapTotal"] - info.get("SwapFree", 0)
    elif SYSTEM == "Darwin":
        total = int(_run(["sysctl", "-n", "hw.memsize"]) or 0) / 1024 ** 3
        vm = _run(["vm_stat"])
        page = 16384
        m = re.search(r"page size of (\d+)", vm)
        if m:
            page = int(m.group(1))
        free = sum(int(x) for x in re.findall(
            r"Pages (?:free|inactive|speculative|purgeable):\s+(\d+)", vm))
        avail = free * page / 1024 ** 3
        m = re.search(r"used = ([\d.,]+)M", _run(["sysctl", "-n", "vm.swapusage"]))
        if m:
            swap_used = float(m.group(1).replace(",", ".")) / 1024
    elif SYSTEM == "Windows":
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                        ("tf", ctypes.c_ulonglong), ("af", ctypes.c_ulonglong),
                        ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                        ("ae", ctypes.c_ulonglong)]
        ms = MS()
        ms.l = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        total, avail = ms.tp / 1024 ** 3, ms.ap / 1024 ** 3
        swap_used = max(0, (ms.tf - ms.af) - (ms.tp - ms.ap)) / 1024 ** 3
    r = lambda x: round(x, 1) if x is not None else None
    return {"ram_gb": r(total), "ram_free_gb": r(avail), "swap_used_gb": r(swap_used)}


def cpu_load():
    """Last je Prozessorkern (1,0 = alle Kerne voll ausgelastet)."""
    try:
        return round(os.getloadavg()[0] / (os.cpu_count() or 1), 2)
    except (AttributeError, OSError):
        return None


def detect():
    info = {"system": SYSTEM, "os": f"{platform.system()} {platform.release()}",
            "arch": platform.machine(), "vendor": "", "model": "", "cpu": "",
            "gpus": [], "unified_memory": False}
    if SYSTEM == "Linux":
        info["vendor"] = _read("/sys/devices/virtual/dmi/id/sys_vendor")
        info["model"] = _read("/sys/devices/virtual/dmi/id/product_name")
        m = re.search(r"model name\s*:\s*(.+)", _read("/proc/cpuinfo"))
        info["cpu"] = m.group(1).strip() if m else platform.processor()
        os_name = re.search(r'PRETTY_NAME="(.+)"', _read("/etc/os-release"))
        if os_name:
            info["os"] = os_name.group(1)
    elif SYSTEM == "Darwin":
        hw = _run(["system_profiler", "SPHardwareDataType"], timeout=15)
        get = lambda k: (re.search(k + r":\s*(.+)", hw) or [None, ""])[1].strip()
        info["vendor"] = "Apple"
        info["model"] = get("Model Name") or _run(["sysctl", "-n", "hw.model"]).strip()
        info["cpu"] = get("Chip") or _run(["sysctl", "-n", "machdep.cpu.brand_string"]).strip()
        info["os"] = "macOS " + platform.mac_ver()[0]
        if info["arch"] == "arm64":
            info["unified_memory"] = True
            info["gpus"] = [{"index": 0, "name": info["cpu"] + " GPU", "vram_gb": None}]
    elif SYSTEM == "Windows":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_ComputerSystem | Select Manufacturer,Model "
                    "| ConvertTo-Csv -NoTypeInformation)[1]"], timeout=20)
        parts = [p.strip('"') for p in out.strip().split('","')]
        if len(parts) == 2:
            info["vendor"], info["model"] = parts
        info["cpu"] = platform.processor()
    nv = nvidia_gpus()
    if nv:
        info["gpus"] = nv
    elif amd_gpu_hwmon():
        info["gpus"] = [{"index": 0, "name": "AMD Grafikkarte", "vram_gb": None}]
    info.update(memory())
    info["cpu_load"] = cpu_load()
    info["display_name"] = default_name(info)
    return info


def default_name(info):
    vendor = info.get("vendor", "")
    model = info.get("model", "")
    for junk in ("Inc.", "Inc", "Corporation", "Computer"):
        vendor = vendor.replace(junk, "").strip()
    if vendor and vendor.lower() in model.lower():
        vendor = ""
    name = f"{vendor} {model}".strip()
    if info.get("system") == "Darwin" and info.get("cpu"):
        name = f"{model} {info['cpu'].replace('Apple ', '')}"
    return name or info.get("os", "Rechner")


def short_hw(info):
    """Ein Satz für Bericht und Oberfläche, z. B. '2× Quadro P4000 (je 8 GB) · 32 GB RAM'."""
    parts = []
    gpus = info.get("gpus", [])
    if gpus and not info.get("unified_memory"):
        names = {}
        for g in gpus:
            names.setdefault(g["name"], []).append(g)
        for name, gs in names.items():
            v = gs[0].get("vram_gb")
            pre = f"{len(gs)}× " if len(gs) > 1 else ""
            from .i18n import t
            vt = f" ({t('hw.each') + ' ' if len(gs) > 1 else ''}{v:g} GB)" if v else ""
            parts.append(f"{pre}{name}{vt}")
    elif info.get("cpu"):
        parts.append(info["cpu"])
    if info.get("ram_gb"):
        from .i18n import t
        parts.append(f"{round(info['ram_gb'])} GB {t('hw.unified') if info.get('unified_memory') else 'RAM'}")
    return " · ".join(parts)
