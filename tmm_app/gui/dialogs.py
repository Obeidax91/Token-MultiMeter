"""Rollenwahl, Einrichtungs-Assistent, Gerätekosten / role choice, setup wizard, device costs."""
import customtkinter as ctk

from .. import __version__
from ..i18n import set_lang, t
from .theme import BG, CARD, CARD_HI, CYAN, DIM, GREEN, GREY, LINE, MAGENTA, PANEL, RED, TEXT
from .widgets import ghost_button, parse_number, primary_button


class RoleChooser(ctk.CTkFrame):
    """Startbildschirm: Zentrale oder Helfer."""

    def __init__(self, root, fonts, settings, on_choose):
        super().__init__(root, fg_color=BG)
        self.on_choose, self.settings = on_choose, settings
        f = fonts
        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.place(relx=0.5, rely=0.5, anchor="center")
        top = ctk.CTkFrame(wrap, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text="TOKENMULTIMETER", font=f.bold, text_color=CYAN).pack(side="left")
        self.lang = ctk.CTkSegmentedButton(top, values=["DE", "EN"], command=self._lang, font=f.small,
                                           selected_color=LINE, unselected_color=CARD, width=90)
        self.lang.set("EN" if settings.get("lang") == "en" else "DE")
        self.lang.pack(side="right")
        self.h = ctk.CTkLabel(wrap, text="", font=f.hero, text_color=TEXT, anchor="w")
        self.h.pack(fill="x", pady=(10, 2))
        self.sub = ctk.CTkLabel(wrap, text="", font=f.txt, text_color=GREY, anchor="w")
        self.sub.pack(fill="x", pady=(0, 22))
        row = ctk.CTkFrame(wrap, fg_color="transparent")
        row.pack()
        self.cards = []
        for role, col in (("central", GREEN), ("helper", MAGENTA)):
            c = ctk.CTkFrame(row, fg_color=CARD, corner_radius=20, border_width=2, border_color=LINE,
                             width=330, height=250, cursor="hand2")
            c.pack(side="left", padx=10)
            c.pack_propagate(False)
            dot = ctk.CTkLabel(c, text="◉" if role == "central" else "◎", font=f.code, text_color=col)
            dot.pack(anchor="w", padx=24, pady=(18, 0))
            name = ctk.CTkLabel(c, text="", font=f.title, text_color=TEXT, anchor="w")
            name.pack(fill="x", padx=24)
            desc = ctk.CTkLabel(c, text="", font=f.small, text_color=GREY, anchor="w", justify="left", wraplength=280)
            desc.pack(fill="x", padx=24, pady=(6, 0))
            for w in (c, dot, name, desc):
                w.bind("<Button-1>", lambda e, r=role: self._choose(r))
                w.bind("<Enter>", lambda e, c=c, col=col: c.configure(border_color=col))
                w.bind("<Leave>", lambda e, c=c: c.configure(border_color=LINE))
            self.cards.append((role, name, desc))
        self.remember = ctk.BooleanVar(value=bool(settings.get("role")))
        self.cb = ctk.CTkCheckBox(wrap, text="", variable=self.remember, font=f.small, text_color=GREY,
                                  fg_color=GREEN, hover_color=GREEN, border_color=DIM)
        self.cb.pack(anchor="w", pady=(18, 0), padx=10)
        ctk.CTkLabel(wrap, text=f"v{__version__}", font=f.tiny, text_color=DIM).pack(anchor="e")
        self._texts()

    def _lang(self, v):
        self.settings["lang"] = "en" if v == "EN" else "de"
        set_lang(self.settings["lang"])
        self._texts()

    def _texts(self):
        self.h.configure(text=t("role.title"))
        self.sub.configure(text=t("role.sub"))
        for role, name, desc in self.cards:
            name.configure(text=t("role." + role))
            desc.configure(text=t(f"role.{role}_desc"))
        self.cb.configure(text=t("role.remember"))

    def _choose(self, role):
        self.settings["role"] = role if self.remember.get() else None
        self.on_choose(role)


class Wizard(ctk.CTkFrame):
    """Einrichtung beim ersten Start: Sprache, Strompreis, Cloud-Vergleich."""

    def __init__(self, root, fonts, settings, on_done):
        super().__init__(root, fg_color=BG)
        self.f, self.settings, self.on_done = fonts, settings, on_done
        self.i = 0
        self.panel = ctk.CTkFrame(self, fg_color=CARD, corner_radius=22, border_width=1, border_color=LINE,
                                  width=560, height=430)
        self.panel.place(relx=0.5, rely=0.5, anchor="center")
        self.panel.pack_propagate(False)
        self.lang_var = ctk.StringVar(value="EN" if settings.get("lang") == "en" else "DE")
        self.price_var = ctk.StringVar(value=str(settings.get("price") or "").replace(".", ","))
        self.cur_var = ctk.StringVar(value=settings.get("currency", "€"))
        self.cloud_var = ctk.StringVar(value=str(settings.get("cloud") or "").replace(".", ","))
        self.render()

    def render(self):
        for w in self.panel.winfo_children():
            w.destroy()
        f, p = self.f, self.panel
        ctk.CTkLabel(p, text="TOKENMULTIMETER · " + t("wiz.title").upper(), font=f.small, text_color=CYAN).pack(anchor="w", padx=34, pady=(30, 0))
        ctk.CTkLabel(p, text=t("wiz.step", n=self.i + 1, total=3), font=f.tiny, text_color=DIM).pack(anchor="w", padx=34)
        bar = ctk.CTkProgressBar(p, height=5, progress_color=GREEN, fg_color=LINE)
        bar.set((self.i + 1) / 3)
        bar.pack(fill="x", padx=34, pady=(8, 18))
        title, text = [("wiz.lang_title", "wiz.lang_text"), ("wiz.price_title", "wiz.price_text"),
                       ("wiz.cloud_title", "wiz.cloud_text")][self.i]
        ctk.CTkLabel(p, text=t(title), font=f.title, text_color=TEXT, anchor="w").pack(fill="x", padx=34)
        ctk.CTkLabel(p, text=t(text), font=f.txt, text_color=GREY, anchor="w", justify="left",
                     wraplength=480).pack(fill="x", padx=34, pady=(6, 18))
        box = ctk.CTkFrame(p, fg_color="transparent")
        box.pack(fill="x", padx=34)
        self.err = ctk.CTkLabel(p, text="", font=f.small, text_color=RED, anchor="w")
        if self.i == 0:
            seg = ctk.CTkSegmentedButton(box, values=["Deutsch", "English"], font=f.bold, height=44,
                                         selected_color=GREEN, selected_hover_color=GREEN, unselected_color=CARD_HI,
                                         text_color=TEXT, command=self._lang)
            seg.set("English" if self.lang_var.get() == "EN" else "Deutsch")
            seg.pack(fill="x")
        elif self.i == 1:
            ctk.CTkLabel(box, text=t("wiz.price_label"), font=f.small, text_color=GREY).grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(box, text=t("wiz.currency"), font=f.small, text_color=GREY).grid(row=0, column=1, sticky="w", padx=(14, 0))
            e = ctk.CTkEntry(box, textvariable=self.price_var, height=42, width=200, font=f.title,
                             fg_color=PANEL, border_color=LINE, text_color=TEXT)
            e.grid(row=1, column=0, sticky="w")
            ctk.CTkSegmentedButton(box, values=["€", "$", "£", "CHF"], variable=self.cur_var, height=42, font=f.bold,
                                   selected_color=LINE, unselected_color=PANEL).grid(row=1, column=1, padx=(14, 0))
            e.focus_set()
        else:
            ctk.CTkLabel(box, text=t("wiz.cloud_label"), font=f.small, text_color=GREY).pack(anchor="w")
            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(anchor="w")
            ctk.CTkEntry(row, textvariable=self.cloud_var, height=42, width=200, font=f.title, placeholder_text="3,00",
                         fg_color=PANEL, border_color=LINE, text_color=TEXT).pack(side="left")
            ctk.CTkLabel(row, text=self.cur_var.get(), font=f.title, text_color=GREY).pack(side="left", padx=10)
        self.err.pack(fill="x", padx=34, pady=(6, 0))
        nav = ctk.CTkFrame(p, fg_color="transparent")
        nav.pack(side="bottom", fill="x", padx=34, pady=28)
        primary_button(nav, t("wiz.finish") if self.i == 2 else t("wiz.next"), self.next, f, width=140).pack(side="right")
        if self.i:
            ghost_button(nav, t("wiz.back"), self.back, f, width=110).pack(side="right", padx=8)

    def _lang(self, v):
        self.lang_var.set("EN" if v == "English" else "DE")
        self.settings["lang"] = "en" if v == "English" else "de"
        set_lang(self.settings["lang"])
        self.render()

    def next(self):
        if self.i == 1:
            try:
                v = parse_number(self.price_var.get())
                if v is None or v < 0:
                    raise ValueError
                self.settings["price"], self.settings["currency"] = v, self.cur_var.get()
            except ValueError:
                self.err.configure(text=t("wiz.invalid"))
                return
        if self.i == 2:
            try:
                self.settings["cloud"] = parse_number(self.cloud_var.get())
            except ValueError:
                self.err.configure(text=t("wiz.invalid"))
                return
            self.settings["lang"] = "en" if self.lang_var.get() == "EN" else "de"
            self.settings["wizard_done"] = True
            return self.on_done()
        self.i += 1
        self.render()

    def back(self):
        self.i = max(0, self.i - 1)
        self.render()


class DeviceCostDialog(ctk.CTkToplevel):
    def __init__(self, parent, fonts, name, values, currency):
        super().__init__(parent)
        self.result = None
        self.title(t("cost.device_title", name=name))
        self.configure(fg_color=PANEL)
        self.resizable(False, False)
        self.transient(parent)
        f = fonts
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(padx=26, pady=22)
        ctk.CTkLabel(box, text=t("cost.device_title", name=name), font=f.h2, text_color=TEXT, anchor="w").grid(row=0, column=0, columnspan=2, sticky="w")
        ctk.CTkLabel(box, text=t("cost.device_text"), font=f.small, text_color=GREY, wraplength=360, justify="left",
                     anchor="w").grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 14))
        self.vars = {}
        for r, (k, label, suffix) in enumerate((("purchase", t("cost.purchase"), currency),
                                                 ("years", t("cost.years"), ""), ("hours", t("cost.hours"), ""))):
            ctk.CTkLabel(box, text=label, font=f.txt, text_color=GREY, anchor="w").grid(row=r + 2, column=0, sticky="w", pady=5)
            v = ctk.StringVar(value=("" if values.get(k) is None else str(values[k]).replace(".", ",")))
            ctk.CTkEntry(box, textvariable=v, width=120, height=34, fg_color=CARD, border_color=LINE,
                         text_color=TEXT, font=f.txt, placeholder_text={"years": "4", "hours": "8"}.get(k, "")).grid(
                row=r + 2, column=1, sticky="e", padx=(14, 0))
            self.vars[k] = v
        self.err = ctk.CTkLabel(box, text="", font=f.small, text_color=RED)
        self.err.grid(row=5, column=0, columnspan=2, sticky="w")
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=6, column=0, columnspan=2, sticky="e", pady=(10, 0))
        primary_button(row, t("save"), self._save, f, height=36, width=110).pack(side="right")
        ghost_button(row, t("cancel"), self.destroy, f, width=110).pack(side="right", padx=8)
        self.after(50, lambda: (self.lift(), self.grab_set()))

    def _save(self):
        try:
            self.result = {k: parse_number(v.get()) for k, v in self.vars.items()}
        except ValueError:
            self.err.configure(text=t("wiz.invalid"))
            return
        self.grab_release()
        self.destroy()
