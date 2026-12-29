"""Farben, Schriften, Einstellungen / colors, fonts, settings."""
import json
import os
import subprocess
import sys

import customtkinter as ctk

BG = "#0B0F14"
PANEL = "#11161D"
CARD = "#171D26"
CARD_HI = "#1E2631"
LINE = "#273040"
TEXT = "#F2F4F7"
GREY = "#9AA4B2"
DIM = "#5F6B78"
GREEN = "#34D399"
GREEN_HOVER = "#2BB583"
BLUE = "#60A5FA"
AMBER = "#F59E0B"
RED = "#F87171"
VIOLET = "#C084FC"
CYAN = "#22E4FF"
MAGENTA = "#FF2BD6"

SETTINGS = os.path.join(os.path.expanduser("~"), ".tokenmultimeter.json")
DEFAULTS = {"lang": None, "price": 0.35, "currency": "€", "cloud": None, "tutorial_done": False,
            "wizard_done": False, "role": None, "names": {}, "device_costs": {}, "model": "qwen3:14b",
            "question": ""}


def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            s.update(json.load(f))
    except (OSError, ValueError):
        pass
    return s


def save_settings(s):
    try:
        with open(SETTINGS, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def resource(*parts):
    """Pfad zu mitgelieferten Dateien, auch in der ausführbaren Datei (PyInstaller)."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, *parts)
    pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # tmm_app/ (auch bei pip install)
    inside = os.path.join(pkg, *parts)
    return inside if os.path.exists(inside) else os.path.join(os.path.dirname(pkg), *parts)


def open_path(path):
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        elif os.name == "nt":
            os.startfile(path)  # noqa
        else:
            subprocess.Popen(["xdg-open", path])
    except OSError:
        pass


class Fonts:
    """Schriften erst nach dem Erzeugen des Fensters anlegen."""

    def __init__(self):
        import tkinter.font as tkfont
        fams = set(tkfont.families())
        fam = next((f for f in ("Inter", "Segoe UI Variable", "Segoe UI", "SF Pro Text", "Helvetica Neue",
                                "Ubuntu", "Cantarell", "DejaVu Sans") if f in fams), None)
        F = lambda size, w="normal": ctk.CTkFont(family=fam, size=size, weight=w) if fam else ctk.CTkFont(size=size, weight=w)
        self.hero = F(30, "bold")
        self.title = F(20, "bold")
        self.h2 = F(15, "bold")
        self.txt = F(13)
        self.bold = F(13, "bold")
        self.small = F(12)
        self.tiny = F(11)
        self.kpi = F(30, "bold")
        self.kpi2 = F(17, "bold")
        self.unit = F(13, "bold")
        self.btn = F(15, "bold")
        self.code = F(46, "bold")
        self.mono = ctk.CTkFont(family="DejaVu Sans Mono" if "DejaVu Sans Mono" in fams else "Courier", size=12)
