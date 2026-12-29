"""Helfer mit kleiner Oberfläche / helper with a small window."""
import time

import customtkinter as ctk

from .. import systeminfo
from ..i18n import phase, set_lang, t
from ..remote import Helper
from ..sensors import MacBackend
from .theme import AMBER, BG, CARD, CYAN, DIM, GREEN, GREY, LINE, MAGENTA, PANEL, RED, TEXT, save_settings
from .widgets import Tooltip, ghost_button


class HelperView(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app.root, fg_color=BG)
        self.app = app
        s = app.settings
        name = getattr(app.args, "name", None) or s.get("names", {}).get("local") or systeminfo.detect()["display_name"]
        self.error = None
        try:
            self.helper = Helper(display_name=name, ollama_url=getattr(app.args, "ollama", None),
                                 code=getattr(app.args, "code", None))
            self.helper.runner.keep_password = True
            self.helper.start()
        except OSError:
            self.helper, self.error = None, t("hw.port_busy", port=8765)
        self.seen = 0
        self.build()
        self.after(500, self.tick)

    def build(self):
        for w in self.winfo_children():
            w.destroy()
        f = self.app.f
        top = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0, height=58)
        top.pack(fill="x")
        top.pack_propagate(False)
        ctk.CTkLabel(top, text="TokenMultiMeter", font=f.title, text_color=TEXT).pack(side="left", padx=(22, 8))
        ctk.CTkLabel(top, text=t("role.helper"), font=f.bold, text_color=MAGENTA).pack(side="left")
        lang = ctk.CTkSegmentedButton(top, values=["DE", "EN"], command=self._lang, font=f.small, width=90,
                                      selected_color=LINE, unselected_color=CARD)
        lang.set("EN" if self.app.settings.get("lang") == "en" else "DE")
        lang.pack(side="right", padx=(6, 20))
        hb = ghost_button(top, "📖  " + t("hdr.help"), lambda: self.app.open_help("multi"), f)
        hb.pack(side="right")
        Tooltip(hb, "help", f)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=26, pady=20)
        if self.error:
            ctk.CTkLabel(body, text=self.error, font=f.h2, text_color=RED, wraplength=420).pack(pady=40)
            return
        c = ctk.CTkFrame(body, fg_color=CARD, corner_radius=20, border_width=1, border_color=LINE)
        c.pack(fill="x")
        ctk.CTkLabel(c, text=t("hw.code").upper(), font=f.small, text_color=DIM).pack(anchor="w", padx=24, pady=(18, 0))
        ctk.CTkLabel(c, text="  ".join(self.helper.code), font=f.code, text_color=CYAN).pack(anchor="w", padx=24)
        ctk.CTkLabel(c, text=t("hw.code_hint"), font=f.small, text_color=GREY).pack(anchor="w", padx=24, pady=(0, 16))
        g = ctk.CTkFrame(c, fg_color="transparent")
        g.pack(fill="x", padx=24, pady=(0, 18))
        g.columnconfigure(1, weight=1)
        ctk.CTkLabel(g, text=t("hw.device"), font=f.small, text_color=GREY).grid(row=0, column=0, sticky="w")
        self.name_var = ctk.StringVar(value=self.helper.name)
        e = ctk.CTkEntry(g, textvariable=self.name_var, height=32, fg_color=PANEL, border_color=LINE,
                         text_color=TEXT, font=f.bold)
        e.grid(row=0, column=1, sticky="ew", padx=(12, 0))
        e.bind("<FocusOut>", lambda ev: self._rename())
        e.bind("<Return>", lambda ev: self._rename())
        Tooltip(e, "rename", f)
        ctk.CTkLabel(g, text=t("hw.ip"), font=f.small, text_color=GREY).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ctk.CTkLabel(g, text=f"{self.helper.ip}   ·   Port {self.helper.port}", font=f.bold, text_color=TEXT).grid(
            row=1, column=1, sticky="w", padx=(12, 0), pady=(8, 0))

        st = ctk.CTkFrame(body, fg_color="transparent")
        st.pack(fill="x", pady=(16, 6))
        self.dot = ctk.CTkLabel(st, text="●", font=f.title, text_color=GREEN)
        self.dot.pack(side="left")
        self.status = ctk.CTkLabel(st, text=t("hw.ready"), font=f.bold, text_color=TEXT)
        self.status.pack(side="left", padx=8)
        self.live = ctk.CTkLabel(st, text="", font=f.small, text_color=GREY)
        self.live.pack(side="right")

        if systeminfo.SYSTEM == "Darwin" and MacBackend.needs_password():
            m = ctk.CTkFrame(body, fg_color=CARD, corner_radius=14)
            m.pack(fill="x", pady=(8, 4))
            ctk.CTkLabel(m, text=t("hw.mac_pw"), font=f.small, text_color=GREY).pack(anchor="w", padx=16, pady=(10, 2))
            row = ctk.CTkFrame(m, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(0, 12))
            self.pw = ctk.CTkEntry(row, show="•", height=32, fg_color=PANEL, border_color=LINE, text_color=TEXT)
            self.pw.pack(side="left", fill="x", expand=True)
            self.pw_btn = ghost_button(row, t("hw.mac_btn"), self._pw, f, color=GREEN)
            self.pw_btn.pack(side="left", padx=(8, 0))

        self.log = ctk.CTkTextbox(body, height=150, fg_color=CARD, text_color=GREY, font=f.small, corner_radius=14)
        self.log.pack(fill="both", expand=True, pady=(10, 8))
        self.log.configure(state="disabled")
        ctk.CTkLabel(body, text=t("hw.info"), font=f.tiny, text_color=DIM, wraplength=460, justify="left").pack(anchor="w")

    def _lang(self, v):
        self.app.settings["lang"] = "en" if v == "EN" else "de"
        set_lang(self.app.settings["lang"])
        save_settings(self.app.settings)
        self.build()

    def _rename(self):
        n = self.name_var.get().strip()
        if n and n != self.helper.name:
            self.helper.rename(n)
            self.app.settings.setdefault("names", {})["local"] = n
            save_settings(self.app.settings)

    def _pw(self):
        self.helper.runner.mac_password = self.pw.get() or None
        self.pw.delete(0, "end")
        self.pw_btn.configure(text="✓ " + t("hw.mac_ok"), state="disabled")

    def _add_log(self, msg, color=None):
        self.log.configure(state="normal")
        self.log.insert("end", time.strftime("%H:%M:%S  ") + msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def tick(self):
        if self.helper and not self.error:
            r = self.helper.runner
            evs = r.poll(self.seen)
            if r.events and self.seen > len(r.events):  # neuer Lauf hat die Liste geleert
                self.seen, evs = 0, r.poll(0)
            self.seen += len(evs)
            last = None
            for e in evs:
                if e["type"] == "log":
                    self._add_log(e["msg"])
                elif e["type"] == "sample":
                    last = e
            if r.running:
                self.dot.configure(text_color=AMBER)
                self.status.configure(text=t("hw.running"))
                if last:
                    parts = [phase(last.get("phase"))]
                    if last.get("tps"):
                        parts.append(f"{last['tps']:.1f} tok/s")
                    if last.get("power_w") is not None:
                        parts.append(f"{last['power_w']:.1f} W")
                    self.live.configure(text=" · ".join(p for p in parts if p))
            elif r.events:
                self.dot.configure(text_color=GREEN)
                self.status.configure(text=t("hw.finished"))
                self.live.configure(text="")
        self.after(500, self.tick)

    def close(self):
        if self.helper:
            self.helper.stop()
