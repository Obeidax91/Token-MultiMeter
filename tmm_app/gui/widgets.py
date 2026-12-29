"""Wiederverwendbare Bausteine / reusable widgets."""
import tkinter as tk

import customtkinter as ctk

from ..i18n import t, tip
from .theme import AMBER, BG, CARD, CARD_HI, DIM, GREEN, GREEN_HOVER, GREY, LINE, PANEL, TEXT


class Tooltip:
    """Erklärung, die beim Drüberfahren nach kurzer Zeit erscheint."""
    active = True

    def __init__(self, widget, text_or_key, fonts, raw=False):
        self.w, self.key, self.raw, self.fonts = widget, text_or_key, raw, fonts
        self.tip = self.job = None
        targets = [widget]
        for attr in ("_canvas", "_text_label", "_image_label"):  # CTk-Widgets bestehen aus Teilen
            if hasattr(widget, attr) and getattr(widget, attr) is not None:
                targets.append(getattr(widget, attr))
        for tw in targets:
            try:
                tw.bind("<Enter>", self._enter, add="+")
                tw.bind("<Leave>", self._leave, add="+")
                tw.bind("<ButtonPress>", self._leave, add="+")
            except (tk.TclError, NotImplementedError, AttributeError, ValueError):
                pass

    def text(self):
        return self.key if self.raw else tip(self.key)

    def _enter(self, _):
        if not Tooltip.active:
            return
        if self.job:
            self.w.after_cancel(self.job)
        self.job = self.w.after(450, self._show)

    def _leave(self, _):
        if self.job:
            self.w.after_cancel(self.job)
            self.job = None
        if self.tip:
            self.tip.destroy()
            self.tip = None

    def _show(self):
        self.job = None
        if self.tip:
            return
        try:
            x = self.w.winfo_rootx() + 14
            y = self.w.winfo_rooty() + self.w.winfo_height() + 6
        except tk.TclError:
            return
        self.tip = top = tk.Toplevel(self.w)
        top.wm_overrideredirect(True)
        top.configure(bg=LINE)
        f = tk.Frame(top, bg="#222A35", padx=12, pady=9)
        f.pack(padx=1, pady=1)
        tk.Label(f, text=self.text(), bg="#222A35", fg=TEXT, wraplength=320, justify="left",
                 font=self.fonts.small).pack()
        top.update_idletasks()
        sw, sh = self.w.winfo_screenwidth(), self.w.winfo_screenheight()
        if x + top.winfo_width() > sw - 10:
            x = sw - top.winfo_width() - 10
        if y + top.winfo_height() > sh - 10:
            y = self.w.winfo_rooty() - top.winfo_height() - 6
        top.wm_geometry(f"+{x}+{y}")


def card(master, **kw):
    kw.setdefault("fg_color", CARD)
    kw.setdefault("corner_radius", 16)
    kw.setdefault("border_width", 1)
    kw.setdefault("border_color", LINE)
    return ctk.CTkFrame(master, **kw)


def primary_button(master, text, command, fonts, **kw):
    kw.setdefault("height", 44)
    return ctk.CTkButton(master, text=text, command=command, fg_color=GREEN, hover_color=GREEN_HOVER,
                         text_color=BG, font=fonts.btn, corner_radius=12, **kw)


def ghost_button(master, text, command, fonts, color=GREY, **kw):
    kw.setdefault("height", 34)
    kw.setdefault("width", 0)
    return ctk.CTkButton(master, text=text, command=command, fg_color=CARD_HI, hover_color=LINE,
                         text_color=color, font=fonts.bold, corner_radius=10, **kw)


def info_button(master, chapter, app, bg=CARD):
    """Kleines ⓘ, öffnet die Anleitung beim passenden Kapitel."""
    b = ctk.CTkButton(master, text="ⓘ", width=26, height=26, corner_radius=13, fg_color=bg,
                      hover_color=LINE, text_color=DIM, font=app.f.bold,
                      command=lambda: app.open_help(chapter))
    Tooltip(b, "info", app.f)
    return b


class Dialog(ctk.CTkToplevel):
    """Modaler Dialog im TokenMultiMeter-Stil mit optionalem Eingabefeld."""

    def __init__(self, parent, fonts, title, text, entry=False, initial="", show=None, buttons=None):
        super().__init__(parent)
        self.result = None
        self.title(title)
        self.configure(fg_color=PANEL)
        self.resizable(False, False)
        self.transient(parent)
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(padx=26, pady=22, fill="both")
        ctk.CTkLabel(box, text=title, font=fonts.h2, text_color=TEXT, anchor="w").pack(fill="x")
        ctk.CTkLabel(box, text=text, font=fonts.txt, text_color=GREY, wraplength=380, justify="left",
                     anchor="w").pack(fill="x", pady=(6, 12))
        self.entry = None
        if entry:
            self.entry = ctk.CTkEntry(box, width=380, height=38, font=fonts.txt, show=show or "",
                                      fg_color=CARD, border_color=LINE, text_color=TEXT)
            self.entry.insert(0, initial or "")
            self.entry.pack(fill="x", pady=(0, 14))
            self.entry.bind("<Return>", lambda e: self._done(True))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x")
        buttons = buttons or ([(t("ok"), True), (t("cancel"), False)] if entry else [(t("ok"), True)])
        for i, (label, val) in enumerate(buttons):
            if i == 0:
                b = primary_button(row, label, lambda v=val: self._done(v), fonts, height=36, width=110)
            else:
                b = ghost_button(row, label, lambda v=val: self._done(v), fonts, width=110)
            b.pack(side="right", padx=(8, 0))
        self.bind("<Escape>", lambda e: self._done(False))
        self.protocol("WM_DELETE_WINDOW", lambda: self._done(False))
        self.after(50, self._grab)

    def _grab(self):
        try:
            self.lift()
            self.grab_set()
            (self.entry or self).focus_force()
        except tk.TclError:
            pass

    def _done(self, val):
        if val is True and self.entry is not None:
            self.result = self.entry.get()
        elif self.entry is None:
            self.result = val
        self.grab_release()
        self.destroy()


def ask_string(parent, fonts, title, text, initial="", show=None):
    d = Dialog(parent, fonts, title, text, entry=True, initial=initial, show=show)
    parent.wait_window(d)
    return d.result


def ask_yes_no(parent, fonts, title, text):
    d = Dialog(parent, fonts, title, text, buttons=[(t("yes"), True), (t("no"), False)])
    parent.wait_window(d)
    return bool(d.result)


def message(parent, fonts, title, text):
    d = Dialog(parent, fonts, title, text)
    parent.wait_window(d)


def parse_number(s):
    """'0,35' oder '0.35' → 0.35, leer → None, ungültig → ValueError."""
    s = (s or "").strip().replace(" ", "")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    else:
        s = s.replace(",", ".")
    return float(s)


def highlight(widget, on):
    """Rahmen hervorheben (Tutorial)."""
    try:
        if on:
            widget._tm_old = (widget.cget("border_width"), widget.cget("border_color"))
            widget.configure(border_width=3, border_color=AMBER)
        elif hasattr(widget, "_tm_old"):
            widget.configure(border_width=widget._tm_old[0], border_color=widget._tm_old[1])
    except (ValueError, tk.TclError):
        pass


__all__ = ["Tooltip", "card", "primary_button", "ghost_button", "info_button", "Dialog", "ask_string",
           "ask_yes_no", "message", "parse_number", "highlight", "GREEN", "DIM"]
