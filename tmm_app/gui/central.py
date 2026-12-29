"""Zentrale: Hauptfenster / control center: main window."""
import os
import pathlib
import threading
import time
import tkinter as tk
import webbrowser

import customtkinter as ctk

from .. import systeminfo
from ..analysis import apply_costs, compare, fairness, live_cost, summarize
from ..i18n import num, phase, set_lang, t, tutorial
from ..remote import HTTP_PORT, RemoteError, RemoteRunner
from ..report import color, fmt, write_report
from ..runner import DEFAULT_PLAN, STEP_IDS, LocalRunner
from ..sensors import MacBackend
from ..systeminfo import short_hw
from .dialogs import DeviceCostDialog
from .theme import (AMBER, BG, BLUE, CARD, CARD_HI, CYAN, DIM, GREEN, GREY, LINE, PANEL, RED, TEXT, VIOLET,
                    open_path, save_settings)
from .widgets import (Tooltip, ask_string, ask_yes_no, card, ghost_button, highlight, info_button, message,
                      parse_number, primary_button)


class State:
    """Alles, was einen Sprachwechsel (Neuaufbau der Oberfläche) überleben muss."""

    def __init__(self):
        self.devices = []          # {"key","name","runner","var","info","remote","ip","port"}
        self.step_on = {s: s in DEFAULT_PLAN["steps"] for s in STEP_IDS}
        self.step_state = {s: "wartet" for s in STEP_IDS}
        self.step_summary = {}
        self.running = False
        self.summaries = []
        self.folder = None
        self.report_name = None
        self.log_items = []        # (zeit, text, stufe)
        self.metric = "tps"
        self.latest = {}
        self.fair_notes = []
        self.run_devs = []
        self.seen = {}
        self.dev_steps = {}
        self.plan = None
        self.t_start = 0
        self.hidden = set()        # entfernte Helfer (Name), werden nicht automatisch neu angezeigt


class CentralView(ctk.CTkFrame):
    def __init__(self, app, state):
        super().__init__(app.root, fg_color=BG)
        self.app, self.s, self.f = app, state, app.f
        self.alive = True
        self.areas = {}
        self.cmp_sig = None
        self.kpi_sig = None
        self.build()
        if not self.s.devices:
            self._add_local()
        else:
            self.render_devices()
            self._update_models()
            self._check_fair(quiet=True)
        for ts, msg, lvl in self.s.log_items:
            self._log_insert(ts, msg, lvl)
        for sid in STEP_IDS:
            self.draw_step(sid)
        self.refresh_results()
        self.after(1500, self.tick_discovery)
        self.after(500, self.tick)

    def destroy(self):
        self.alive = False
        super().destroy()

    # ================================================================ Aufbau
    def build(self):
        f = self.f
        top = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0, height=62, border_width=0, border_color=PANEL)
        top.pack(fill="x")
        top.pack_propagate(False)
        self.areas["header"] = top
        ctk.CTkLabel(top, text="TokenMultiMeter", font=f.title, text_color=TEXT).pack(side="left", padx=(22, 10))
        ctk.CTkLabel(top, text=t("app.tagline"), font=f.txt, text_color=DIM).pack(side="left")
        lang = ctk.CTkSegmentedButton(top, values=["DE", "EN"], command=self.switch_lang, font=f.small, width=90,
                                      selected_color=LINE, unselected_color=CARD, selected_hover_color=LINE)
        lang.set("EN" if self.app.settings.get("lang") == "en" else "DE")
        lang.pack(side="right", padx=(6, 20))
        Tooltip(lang, "lang", f)
        tour = ghost_button(top, "▶  " + t("hdr.tutorial"), self.start_tutorial, f)
        tour.pack(side="right", padx=4)
        Tooltip(tour, "tour", f)
        hb = ghost_button(top, "📖  " + t("hdr.help"), lambda: self.app.open_help("overview"), f, color=CYAN,
                          border_width=0, border_color=CARD_HI)
        hb.pack(side="right", padx=4)
        Tooltip(hb, "help", f)
        self.areas["help"] = hb
        self.fair_btn = ctk.CTkButton(top, text="", font=f.small, fg_color="transparent", hover_color=CARD,
                                      text_color=GREY, width=0, command=self.show_fair_details)
        self.fair_btn.pack(side="right", padx=10)
        Tooltip(self.fair_btn, "fair", f)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=14)
        side = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=18, width=340, border_width=1, border_color=LINE)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.build_side(side)
        main = ctk.CTkFrame(body, fg_color="transparent")
        main.pack(side="left", fill="both", expand=True, padx=(14, 0))
        main.columnconfigure(0, weight=5, uniform="m")
        main.columnconfigure(1, weight=3, uniform="m")
        main.rowconfigure(1, weight=5)
        main.rowconfigure(2, weight=4)
        self.build_kpis(main)
        self.build_chart(main)
        self.build_timing(main)
        self.build_compare(main)
        self.build_log(main)

    def section(self, parent, key, chapter):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(14, 4))
        ctk.CTkLabel(row, text=t(key), font=self.f.tiny, text_color=DIM).pack(side="left")
        info_button(row, chapter, self.app, bg=PANEL).pack(side="right")
        return row

    def build_side(self, side):
        f = self.f
        bt = ctk.CTkFrame(side, fg_color=PANEL, border_width=0, border_color=PANEL, corner_radius=14)
        bt.pack(side="bottom", fill="x", padx=8, pady=(4, 12))
        self.areas["start"] = bt
        self.start_btn = primary_button(bt, "", self.start_stop, f, height=50)
        self.start_btn.pack(fill="x", padx=8, pady=(6, 0))
        Tooltip(self.start_btn, "start", f)
        self.status_lbl = ctk.CTkLabel(bt, text=t("status.ready"), font=f.small, text_color=DIM)
        self.status_lbl.pack(pady=(6, 2))
        self._start_text()

        sc = ctk.CTkScrollableFrame(side, fg_color=PANEL, scrollbar_button_color=LINE,
                                    scrollbar_button_hover_color=DIM)
        sc.pack(fill="both", expand=True, padx=2, pady=(6, 0))

        st = ctk.CTkFrame(sc, fg_color="transparent", border_width=0, border_color=PANEL, corner_radius=14)
        st.pack(fill="x")
        self.areas["steps"] = st
        self.section(st, "sec.testplan", "tests")
        self.step_rows = {}
        for sid in STEP_IDS:
            row = ctk.CTkFrame(st, fg_color=CARD, corner_radius=12, border_width=1, border_color=LINE, height=42,
                               cursor="hand2")
            row.pack(fill="x", padx=14, pady=3)
            row.pack_propagate(False)
            icon = tk.Canvas(row, width=22, height=22, bg=CARD, highlightthickness=0, cursor="hand2")
            icon.pack(side="left", padx=(12, 8))
            lbl = ctk.CTkLabel(row, text=t("step." + sid), font=f.txt, text_color=TEXT, anchor="w", cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True)
            stat = ctk.CTkLabel(row, text="", font=f.small, text_color=DIM, cursor="hand2")
            stat.pack(side="right", padx=12)
            self.step_rows[sid] = (row, icon, lbl, stat)
            for w in (row, icon, lbl, stat):
                w.bind("<Button-1>", lambda e, s=sid: self.toggle_step(s))
            for w in (row, lbl, stat):
                Tooltip(w, "step." + sid, f)
            Tooltip(icon, "step." + sid, f)

        dv = ctk.CTkFrame(sc, fg_color="transparent", border_width=0, border_color=PANEL, corner_radius=14)
        dv.pack(fill="x")
        self.areas["devices"] = dv
        sec = self.section(dv, "sec.devices", "multi")
        rf = ctk.CTkButton(sec, text="⟳  " + t("dev.refresh"), font=f.tiny, height=24, width=0, corner_radius=12,
                           fg_color=CARD, hover_color=LINE, text_color=BLUE, command=self.refresh_devices)
        rf.pack(side="right", padx=(0, 6))
        Tooltip(rf, "refresh", f)
        self.dev_box = ctk.CTkFrame(dv, fg_color="transparent")
        self.dev_box.pack(fill="x", padx=14)
        add = ctk.CTkButton(dv, text=t("dev.add_ip"), font=f.small, fg_color="transparent", hover_color=CARD,
                            text_color=BLUE, anchor="w", height=26, command=self.add_by_ip)
        add.pack(fill="x", padx=14, pady=(2, 0))
        Tooltip(add, "add_ip", f)

        se = ctk.CTkFrame(sc, fg_color="transparent", border_width=0, border_color=PANEL, corner_radius=14)
        se.pack(fill="x")
        self.areas["settings"] = se
        self.section(se, "sec.settings", "quickstart")
        g = ctk.CTkFrame(se, fg_color="transparent")
        g.pack(fill="x", padx=18)
        g.columnconfigure(0, weight=1)

        def lab(r, key, tipkey):
            l = ctk.CTkLabel(g, text=t(key), font=f.txt, text_color=GREY, anchor="w")
            l.grid(row=r, column=0, sticky="w", pady=5)
            Tooltip(l, tipkey, f)

        lab(0, "set.model", "model")
        self.model_var = ctk.StringVar(value=self.app.settings.get("model", DEFAULT_PLAN["model"]))
        self.model_cb = ctk.CTkComboBox(g, variable=self.model_var, width=170, height=32, font=f.small,
                                        fg_color=CARD, border_color=LINE, button_color=LINE, dropdown_fg_color=CARD,
                                        command=lambda v: self._check_fair(quiet=True))
        self.model_cb.grid(row=0, column=1, sticky="e")
        Tooltip(self.model_cb, "model", f)
        pull = ctk.CTkButton(g, text=t("set.pull"), font=f.small, fg_color="transparent", hover_color=CARD,
                             text_color=BLUE, width=0, height=22, command=self.pull_model)
        pull.grid(row=1, column=1, sticky="e")
        Tooltip(pull, "pull", f)
        lab(2, "set.repeats", "repeats")
        self.rep_var = ctk.StringVar(value=str(self.app.settings.get("repeats", 3)))
        om = ctk.CTkOptionMenu(g, values=[str(i) for i in range(1, 11)], variable=self.rep_var, width=70, height=30,
                               fg_color=CARD, button_color=LINE, font=f.small)
        om.grid(row=2, column=1, sticky="e")
        Tooltip(om, "repeats", f)
        lab(3, "set.sustained", "sustained")
        self.sus_var = ctk.StringVar(value=str(self.app.settings.get("sustained", 5)))
        om2 = ctk.CTkOptionMenu(g, values=[str(i) for i in range(2, 21)], variable=self.sus_var, width=70, height=30,
                                fg_color=CARD, button_color=LINE, font=f.small)
        om2.grid(row=3, column=1, sticky="e")
        Tooltip(om2, "sustained", f)
        lab(4, "set.cooldown", "cooldown")
        self.cool_var = ctk.BooleanVar(value=self.app.settings.get("cooldown", True))
        sw = ctk.CTkSwitch(g, text="", variable=self.cool_var, progress_color=GREEN, width=46)
        sw.grid(row=4, column=1, sticky="e")
        Tooltip(sw, "cooldown", f)

        co = ctk.CTkFrame(sc, fg_color="transparent")
        co.pack(fill="x", pady=(0, 10))
        self.section(co, "sec.costs", "costs")
        g2 = ctk.CTkFrame(co, fg_color="transparent")
        g2.pack(fill="x", padx=18)
        g2.columnconfigure(0, weight=1)
        l = ctk.CTkLabel(g2, text=t("cost.price"), font=f.txt, text_color=GREY, anchor="w")
        l.grid(row=0, column=0, sticky="w", pady=5)
        Tooltip(l, "price", f)
        self.price_var = ctk.StringVar(value=num(self.app.settings.get("price") or 0, 2))
        pe = ctk.CTkEntry(g2, textvariable=self.price_var, width=80, height=30, fg_color=CARD, border_color=LINE,
                          text_color=TEXT, font=f.small, justify="right")
        pe.grid(row=0, column=1, sticky="e")
        pe.bind("<FocusOut>", lambda e: self.save_costs())
        pe.bind("<Return>", lambda e: self.save_costs())
        Tooltip(pe, "price", f)
        self.cur_var = ctk.StringVar(value=self.app.settings.get("currency", "€"))
        cur = ctk.CTkOptionMenu(g2, values=["€", "$", "£", "CHF"], variable=self.cur_var, width=64, height=30,
                                fg_color=CARD, button_color=LINE, font=f.small, command=lambda v: self.save_costs())
        cur.grid(row=0, column=2, sticky="e", padx=(6, 0))
        l2 = ctk.CTkLabel(g2, text=t("cost.cloud"), font=f.txt, text_color=GREY, anchor="w")
        l2.grid(row=1, column=0, sticky="w", pady=5)
        Tooltip(l2, "cloud", f)
        c = self.app.settings.get("cloud")
        self.cloud_var = ctk.StringVar(value=num(c, 2) if c else "")
        ce = ctk.CTkEntry(g2, textvariable=self.cloud_var, width=80, height=30, fg_color=CARD, border_color=LINE,
                          text_color=TEXT, font=f.small, justify="right", placeholder_text="–")
        ce.grid(row=1, column=1, sticky="e")
        ce.bind("<FocusOut>", lambda e: self.save_costs())
        ce.bind("<Return>", lambda e: self.save_costs())
        Tooltip(ce, "cloud", f)

    def build_kpis(self, main):
        f = self.f
        row = ctk.CTkFrame(main, fg_color="transparent", border_width=0, border_color=BG, corner_radius=18)
        row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        self.areas["kpis"] = row
        self.kpis = {}
        spec = [("tps", "kpi.tps", "tok/s", GREEN, 60), ("power", "kpi.power", "W", AMBER, 250),
                ("temp", "kpi.temp", "°C", RED, 100), ("clock", "kpi.clock", "MHz", BLUE, 2000),
                ("cost", "kpi.cost", "", VIOLET, None)]
        for i, (key, label, unit, col, mx) in enumerate(spec):
            row.columnconfigure(i, weight=1, uniform="k")
            c = card(row, height=118)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 4 else 6))
            c.grid_propagate(False)
            head = ctk.CTkLabel(c, text=t(label) + (f"  ·  {t('kpi.per_mtok')}" if key == "cost" else ""),
                                font=f.small if key == "cost" else f.txt, text_color=GREY, anchor="w")
            head.place(x=18, y=12)
            vals = ctk.CTkFrame(c, fg_color="transparent")
            vals.place(x=16, y=38, relwidth=0.86)
            bar = ctk.CTkProgressBar(c, height=5, progress_color=col, fg_color=LINE, corner_radius=3)
            bar.place(x=18, rely=1.0, y=-18, relwidth=0.84)
            bar.set(0)
            self.kpis[key] = {"vals": vals, "unit": unit, "color": col, "bar": bar, "max": mx, "rows": []}
            for w in (c, head):
                Tooltip(w, "kpi." + key, f)

    def build_chart(self, main):
        f = self.f
        c = card(main)
        c.grid(row=1, column=0, sticky="nsew", padx=(0, 7), pady=(0, 14))
        self.areas["chart"] = c
        head = ctk.CTkFrame(c, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 0))
        l = ctk.CTkLabel(head, text=t("chart.title"), font=f.h2, text_color=TEXT)
        l.pack(side="left")
        info_button(head, "power", self.app).pack(side="left", padx=6)
        self.metric_map = {"tok/s": "tps", "W": "power_w", "°C": "temp_c", "MHz": "clock_mhz"}
        seg = ctk.CTkSegmentedButton(head, values=list(self.metric_map), command=self.set_metric, font=f.small,
                                     selected_color=LINE, unselected_color=CARD, selected_hover_color=LINE)
        seg.set(next(k for k, v in self.metric_map.items() if v == self.s.metric))
        seg.pack(side="right")
        self.chart = tk.Canvas(c, bg=CARD, highlightthickness=0)
        self.chart.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        self.chart.bind("<Configure>", lambda e: self.draw_chart())
        Tooltip(self.chart, "chart", f)
        Tooltip(l, "chart", f)

    def build_timing(self, main):
        f = self.f
        c = card(main)
        c.grid(row=1, column=1, sticky="nsew", padx=(7, 0), pady=(0, 14))
        self.areas["timing"] = c
        head = ctk.CTkFrame(c, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))
        l = ctk.CTkLabel(head, text=t("timing.title"), font=f.h2, text_color=TEXT)
        l.pack(side="left")
        info_button(head, "tests", self.app).pack(side="left", padx=6)
        self.timing = tk.Canvas(c, bg=CARD, highlightthickness=0)
        self.timing.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.timing.bind("<Configure>", lambda e: self.draw_timing())
        Tooltip(self.timing, "timing", f)
        Tooltip(l, "timing", f)

    def build_compare(self, main):
        f = self.f
        c = card(main)
        c.grid(row=2, column=0, sticky="nsew", padx=(0, 7))
        self.areas["compare"] = c
        head = ctk.CTkFrame(c, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))
        l = ctk.CTkLabel(head, text=t("compare.title"), font=f.h2, text_color=TEXT)
        l.pack(side="left")
        info_button(head, "fairness", self.app).pack(side="left", padx=6)
        Tooltip(l, "compare", f)
        self.cmp = ctk.CTkScrollableFrame(c, fg_color=CARD, scrollbar_button_color=LINE)
        self.cmp.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def build_log(self, main):
        f = self.f
        c = card(main)
        c.grid(row=2, column=1, sticky="nsew", padx=(7, 0))
        self.areas["log"] = c
        head = ctk.CTkFrame(c, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(12, 4))
        l = ctk.CTkLabel(head, text=t("log.title"), font=f.h2, text_color=TEXT)
        l.pack(side="left")
        info_button(head, "files", self.app).pack(side="left", padx=6)
        Tooltip(l, "log", f)
        btns = ctk.CTkFrame(c, fg_color="transparent")
        btns.pack(side="bottom", fill="x", padx=14, pady=(4, 14))
        for text, key, col, cmd in [(t("btn.report"), "report", GREEN, self.open_report),
                                    (t("btn.csv"), "csv", BLUE, self.open_csv),
                                    (t("btn.folder"), "folder", GREY, self.open_folder)]:
            b = ghost_button(btns, text, cmd, f, color=col)
            b.pack(side="left", fill="x", expand=True, padx=3)
            Tooltip(b, key, f)
        self.log_txt = ctk.CTkTextbox(c, fg_color=CARD, text_color=GREY, font=f.small, wrap="word", height=80)
        self.log_txt.pack(fill="both", expand=True, padx=12)
        tb = self.log_txt._textbox
        for tag, col in (("info", GREY), ("warn", AMBER), ("error", RED), ("ok", GREEN), ("time", DIM)):
            tb.tag_configure(tag, foreground=col)
        self.log_txt.configure(state="disabled")

    # ================================================================ Testplan
    def toggle_step(self, sid):
        if self.s.running:
            return
        if sid == "eigene" and not self.s.step_on[sid]:
            q = ask_string(self.app.root, self.f, t("dlg.question_title"), t("dlg.question_text"),
                           initial=self.app.settings.get("question", ""))
            if not q or not q.strip():
                return
            self.app.settings["question"] = q.strip()
            save_settings(self.app.settings)
        self.s.step_on[sid] = not self.s.step_on[sid]
        self.s.step_state[sid] = "wartet"
        self.s.step_summary.pop(sid, None)
        self.draw_step(sid)

    def fmt_summary(self, sid):
        parts = []
        for v in self.s.step_summary.get(sid, []):
            if isinstance(v, dict):
                parts.append(fmt(v["v"], v["u"], "prefill_tps" if v.get("d") == 0 else ""))
            elif v == "warn":
                parts.append(t("st.warning"))
            elif v == "skipped":
                parts.append(t("st.skipped"))
        if len(set(parts)) == 1:
            parts = parts[:1]
        txt = " / ".join(parts)
        if len(txt) > 20:
            txt = txt.replace(" tok/s", "")
        return txt

    def draw_step(self, sid):
        row, icon, lbl, stat = self.step_rows[sid]
        on, state = self.s.step_on[sid], self.s.step_state[sid]
        icon.delete("all")
        active = state == "läuft"
        bg = "#2A2414" if active else CARD
        row.configure(fg_color=bg, border_color=AMBER if active else LINE)
        icon.configure(bg=bg)
        if not on:
            icon.create_oval(4, 4, 18, 18, outline=DIM, width=2)
            icon.create_line(8, 11, 14, 11, fill=DIM, width=2)
            lbl.configure(text_color=DIM, font=self.f.txt)
            stat.configure(text=t("st.off"), text_color=DIM)
            return
        lbl.configure(text_color=TEXT, font=self.f.bold if active else self.f.txt)
        if state == "fertig":
            icon.create_oval(3, 3, 19, 19, fill=GREEN, outline=GREEN)
            icon.create_line(7, 11, 10, 14, 15, 8, fill=BG, width=2.5)
            txt = self.fmt_summary(sid) or t("st.done")
            stat.configure(text=txt, text_color=AMBER if t("st.warning") in txt else GREEN)
        elif active:
            icon.create_oval(3, 3, 19, 19, outline=AMBER, width=3)
            stat.configure(text=t("st.running"), text_color=AMBER)
        elif state == "fehler":
            icon.create_oval(3, 3, 19, 19, fill=RED, outline=RED)
            icon.create_line(8, 8, 14, 14, fill=BG, width=2)
            icon.create_line(14, 8, 8, 14, fill=BG, width=2)
            stat.configure(text=t("st.error"), text_color=RED)
        else:
            icon.create_oval(4, 4, 18, 18, outline=DIM, width=2)
            stat.configure(text=t("st.waiting"), text_color=DIM)

    # ================================================================ Rechner
    def _add_local(self):
        info = systeminfo.detect()
        name = (getattr(self.app.args, "name", None) or self.app.settings.get("names", {}).get("local")
                or info["display_name"])
        runner = LocalRunner(getattr(self.app.args, "ollama", None), display_name=name)
        d = {"key": "local", "name": name, "runner": runner, "var": ctk.BooleanVar(value=True), "info": None,
             "remote": False}
        self.s.devices.append(d)
        self.render_devices()
        threading.Thread(target=self._describe, args=(d,), daemon=True).start()

    def _describe(self, d):
        try:
            d["info"] = d["runner"].describe()
        except Exception as e:  # noqa
            d["info"] = {"ollama_error": str(e)}
        self.after_safe(self._after_describe)

    def after_safe(self, fn):
        try:
            self.app.root.after(0, lambda: self.app.view_call(fn.__name__))
        except (RuntimeError, tk.TclError):
            pass

    def _after_describe(self):
        self.render_devices()
        self._update_models()
        self._check_fair(quiet=True)

    def active(self):
        return [d for d in self.s.devices if d["var"].get() and d.get("runner")]

    def render_devices(self):
        f = self.f
        for w in self.dev_box.winfo_children():
            w.destroy()
        act = self.active()
        for d in self.s.devices:
            col = color(act.index(d)) if d in act else LINE
            row = ctk.CTkFrame(self.dev_box, fg_color=CARD, corner_radius=12, border_width=1 if d not in act else 2,
                               border_color=col)
            row.pack(fill="x", pady=3)
            cb = ctk.CTkCheckBox(row, text="", variable=d["var"], width=22, checkbox_width=20, checkbox_height=20,
                                 fg_color=col if d in act else GREEN, hover_color=GREEN, border_color=DIM,
                                 command=lambda d=d: self.on_device_toggle(d))
            cb.pack(side="left", padx=(10, 4), pady=8)
            box = ctk.CTkFrame(row, fg_color="transparent")
            box.pack(side="left", fill="x", expand=True, pady=6)
            nm = ctk.CTkLabel(box, text=d["name"], font=f.bold, text_color=TEXT, anchor="w")
            nm.pack(fill="x")
            nm.bind("<Double-Button-1>", lambda e, d=d: self.rename(d))
            Tooltip(nm, "rename", f)
            info = d.get("info") or {}
            sub = t("dev.this") if d["key"] == "local" else f"{t('dev.helper')} · {d['ip']}" + (
                "" if d.get("runner") else f" · {t('dev.code_missing')}")
            if info.get("ollama_error"):
                sub += f" · {t('dev.ollama_missing')}"
            elif info:
                sub += " · " + short_hw(info)[:30]
            ctk.CTkLabel(box, text=sub, font=f.tiny, text_color=RED if info.get("ollama_error") else GREY,
                         anchor="w").pack(fill="x")
            gear = ctk.CTkButton(row, text="⚙", width=28, height=28, corner_radius=14, fg_color=CARD,
                                 hover_color=LINE, text_color=GREY if not self._dev_cost(d) else VIOLET,
                                 font=f.bold, command=lambda d=d: self.edit_costs(d))
            gear.pack(side="right", padx=6)
            Tooltip(gear, "gear", f)
            if d.get("remote") and not self.s.running:
                rm = ctk.CTkButton(row, text="✕", width=26, height=26, corner_radius=13, fg_color=CARD,
                                   hover_color="#4A2228", text_color=GREY, font=f.bold,
                                   command=lambda d=d: self.remove_device(d))
                rm.pack(side="right")
                Tooltip(rm, t("dev.remove"), f, raw=True)
        if len(self.s.devices) == 1:
            ctk.CTkLabel(self.dev_box, text=t("dev.searching"), font=f.tiny, text_color=DIM, anchor="w").pack(fill="x", pady=(2, 0))

    def refresh_devices(self):
        """Neu suchen: entfernte Helfer freigeben, veraltete Einträge aufräumen, sofort neu einlesen."""
        if self.s.running:
            return
        self.s.hidden.clear()
        active = self.app.discovery.active()
        before = {d["key"] for d in self.s.devices}
        # nicht verbundene Helfer, die sich nicht mehr melden, entfernen
        self.s.devices = [d for d in self.s.devices if not d.get("remote") or d.get("runner") or d["key"] in active]
        self.log(t("log.searching"))
        self.tick_discovery(once=True)
        self.render_devices()
        self.after(4000, lambda: self._search_result(before))
        for d in self.s.devices:  # Daten der verbundenen Rechner auffrischen (Modelle, Speicher)
            if d.get("runner"):
                threading.Thread(target=self._describe, args=(d,), daemon=True).start()

    def _search_result(self, before):
        if not self.alive:
            return
        self.tick_discovery(once=True)
        if not ({d["key"] for d in self.s.devices} - before):
            self.log(t("log.search_none"))

    def remove_device(self, d):
        if d in self.s.devices and d.get("remote") and not self.s.running:
            self.s.devices.remove(d)
            self.s.hidden.add(d["name"])  # nicht sofort wieder automatisch anzeigen
            self.render_devices()
            self._update_models()
            self._check_fair(quiet=True)

    def _dev_cost(self, d):
        return self.app.settings.get("device_costs", {}).get(d["name"]) or {}

    def edit_costs(self, d):
        dlg = DeviceCostDialog(self.app.root, self.f, d["name"], self._dev_cost(d), self.app.settings.get("currency", "€"))
        self.app.root.wait_window(dlg)
        if dlg.result is not None:
            self.app.settings.setdefault("device_costs", {})[d["name"]] = dlg.result
            save_settings(self.app.settings)
            self.render_devices()
            self.refresh_results(force=True)

    def rename(self, d):
        if self.s.running:
            return
        new = ask_string(self.app.root, self.f, t("hw.device"), t("dlg.rename"), initial=d["name"])
        if new and new.strip():
            old, d["name"] = d["name"], new.strip()
            dc = self.app.settings.setdefault("device_costs", {})
            if old in dc:
                dc[d["name"]] = dc.pop(old)
            if d["key"] == "local":
                d["runner"].info["display_name"] = d["name"]
                self.app.settings.setdefault("names", {})["local"] = d["name"]
            save_settings(self.app.settings)
            self.render_devices()

    def on_device_toggle(self, d):
        if self.s.running:
            d["var"].set(not d["var"].get())
            return
        if d["var"].get() and d.get("remote") and not d.get("runner"):
            self.connect(d)
        self.render_devices()
        self.kpi_sig = None
        self.render_kpis()
        self._update_models()
        self._check_fair(quiet=True)

    def connect(self, d, code=None):
        code = code or ask_string(self.app.root, self.f, t("dlg.code_title"), t("dlg.code_text", name=d["name"]))
        if not code:
            d["var"].set(False)
            self.render_devices()
            return

        def work():
            try:
                r = RemoteRunner(d["ip"], d["port"], code.strip())
                d["runner"], d["info"] = r, r.info
                d["name"] = r.info.get("display_name", d["name"])
                self.log(t("log.connected", name=d["name"]), "ok")
                self.after_safe(self._after_describe)
            except RemoteError as e:
                msg = str(e)
                d["var"].set(False)
                self.after_safe(self.render_devices)
                self.app.root.after(0, lambda: message(self.app.root, self.f, t("dlg.helper_error"), msg))
        threading.Thread(target=work, daemon=True).start()

    def add_by_ip(self):
        ip = ask_string(self.app.root, self.f, t("dlg.ip_title"), t("dlg.ip_text"))
        if not ip or not ip.strip():
            return
        import ipaddress
        ip, _, port = ip.strip().partition(":")
        try:
            ipaddress.ip_address(ip)
            port = int(port or HTTP_PORT)
        except ValueError:
            return message(self.app.root, self.f, t("dlg.ip_title"), t("dlg.ip_invalid"))
        self.s.hidden.clear()
        d = self._remote_entry(ip, port, ip)
        d["var"].set(True)
        self.connect(d)
        self.render_devices()

    def _remote_entry(self, ip, port, name):
        key = f"{ip}:{port}"
        for d in self.s.devices:
            if d["key"] == key:
                return d
        d = {"key": key, "name": name, "ip": ip, "port": port, "runner": None,
             "var": ctk.BooleanVar(value=False), "info": None, "remote": True}
        self.s.devices.append(d)
        return d

    def tick_discovery(self, once=False):
        if not self.alive:
            return
        changed = False
        for key, h in self.app.discovery.active().items():
            if h["name"] in self.s.hidden:
                continue
            if not any(d["key"] == key for d in self.s.devices):
                # gleicher Helfer mit neuer IP (DHCP)? Dann alten, nicht verbundenen Eintrag ersetzen
                old = next((d for d in self.s.devices if d.get("remote") and not d.get("runner")
                            and d["name"] == h["name"]), None)
                if old:
                    self.s.devices.remove(old)
                self._remote_entry(h["ip"], h["port"], h["name"])
                self.log(t("log.helper_found", name=h["name"], ip=h["ip"]), "ok")
                changed = True
        if changed:
            self.render_devices()
        if not once:
            self.after(2000, self.tick_discovery)

    # ================================================================ Modell, Fairness, Kosten
    def _update_models(self):
        names = []
        for d in self.active():
            for m in (d.get("info") or {}).get("models", []):
                if m["name"] not in names:
                    names.append(m["name"])
        self.model_cb.configure(values=names or [self.model_var.get()])
        if names and self.model_var.get() not in names:
            self.model_var.set("qwen3:14b" if "qwen3:14b" in names else names[0])

    def _check_fair(self, quiet=False):
        infos = []
        for d in self.active():
            i = dict(d.get("info") or {})
            i["display_name"] = d["name"]
            infos.append(i)
        ok, notes = fairness(infos, self.model_var.get())
        worst = "ok"
        for level, _ in notes:
            if level == "error" or (level == "warn" and worst != "error"):
                worst = level
        icon = {"ok": "✓", "warn": "⚠", "error": "✕"}[worst]
        self.fair_btn.configure(text=f"{icon}  {t('fair.' + worst)}", text_color={"ok": GREEN, "warn": AMBER, "error": RED}[worst])
        self.s.fair_notes_preview = notes
        if not quiet:
            for level, msg in notes:
                self.log(msg, "ok" if level == "ok" else level)
        return ok, notes, worst

    def show_fair_details(self):
        notes = getattr(self.s, "fair_notes_preview", [])
        message(self.app.root, self.f, t("dlg.fair_title"),
                "\n".join(("✓ " if l == "ok" else "• ") + m for l, m in notes) or "–")

    def save_costs(self):
        try:
            p = parse_number(self.price_var.get())
            c = parse_number(self.cloud_var.get())
        except ValueError:
            message(self.app.root, self.f, t("sec.costs"), t("wiz.invalid"))
            return
        s = self.app.settings
        s["price"] = p or 0
        s["cloud"] = c
        s["currency"] = self.cur_var.get()
        save_settings(s)
        self.refresh_results(force=True)

    def cost_cfg(self):
        s = self.app.settings
        return {"price": s.get("price") or 0, "currency": s.get("currency", "€"), "cloud": s.get("cloud")}

    def pull_model(self):
        model = self.model_var.get().strip()
        missing = [d for d in self.active() if not any(
            m["name"] == model for m in (d.get("info") or {}).get("models", []))]
        if not missing:
            message(self.app.root, self.f, t("dlg.pull_title"), t("dlg.model_present", model=model))
            return
        if not ask_yes_no(self.app.root, self.f, t("dlg.pull_title"),
                          t("dlg.pull_text", model=model, devices=", ".join(d["name"] for d in missing))):
            return
        for d in missing:
            self.log(t("log.pull_start", model=model, name=d["name"]))
            if d.get("remote"):
                d["runner"].pull(model)
                continue

            def work(dev=d):
                last = [0]

                def prog(p):
                    if p.get("total") and time.time() - last[0] > 5:
                        last[0] = time.time()
                        self.log(f"{dev['name']}: {100 * p.get('completed', 0) / p['total']:.0f} %")
                try:
                    dev["runner"].ollama.pull(model, prog)
                    self.log(t("log.pull_done", model=model, name=dev["name"]), "ok")
                except Exception as e:  # noqa
                    self.log(t("log.pull_fail", err=e), "error")
                self._describe(dev)
            threading.Thread(target=work, daemon=True).start()

    # ================================================================ Start/Stopp
    def _start_text(self):
        self.start_btn.configure(text=("■  " + t("btn.stop")) if self.s.running else ("▶  " + t("btn.start")),
                                 fg_color=RED if self.s.running else GREEN,
                                 hover_color="#E05A5A" if self.s.running else "#2BB583")

    def start_stop(self):
        if self.s.running:
            for d in self.s.run_devs:
                d["runner"].stop()
            self.status_lbl.configure(text=t("status.stopping"))
            return
        devs = self.active()
        if not devs:
            return message(self.app.root, self.f, t("sec.devices"), t("dlg.no_device"))
        steps = [s for s in STEP_IDS if self.s.step_on[s]]
        if not steps:
            return message(self.app.root, self.f, t("sec.testplan"), t("dlg.no_step"))
        self.save_costs()
        self.status_lbl.configure(text=t("status.checking"))
        self.start_btn.configure(state="disabled")

        def prepare():
            for d in devs:
                try:
                    d["info"] = d["runner"].describe()
                except Exception as e:  # noqa
                    d["info"] = {"ollama_error": str(e)}
            self.app.root.after(0, lambda: self.app.view_call("_start_checked", devs, steps))
        threading.Thread(target=prepare, daemon=True).start()

    def _start_checked(self, devs, steps):
        s = self.s
        self.start_btn.configure(state="normal")
        s.log_items = []
        self.log_txt.configure(state="normal")
        self.log_txt.delete("1.0", "end")
        self.log_txt.configure(state="disabled")
        ok, notes, worst = self._check_fair()
        if not ok:
            self.status_lbl.configure(text=t("status.ready"))
            return message(self.app.root, self.f, t("dlg.fair_title"), "\n".join(m for l, m in notes if l == "error"))
        if worst == "warn" and not ask_yes_no(self.app.root, self.f, t("dlg.fair_title"),
                                              "\n".join(m for l, m in notes if l == "warn") + "\n\n" + t("dlg.start_anyway")):
            self.status_lbl.configure(text=t("status.ready"))
            return
        local = next((d for d in devs if d["key"] == "local"), None)
        if local and systeminfo.SYSTEM == "Darwin" and MacBackend.needs_password() and not local["runner"].mac_password:
            pw = ask_string(self.app.root, self.f, t("dlg.mac_pw_title"), t("dlg.mac_pw_text"), show="•")
            local["runner"].mac_password = pw or None
            local["runner"].keep_password = bool(pw)
        st = self.app.settings
        st.update(model=self.model_var.get().strip(), repeats=int(self.rep_var.get()),
                  sustained=int(self.sus_var.get()), cooldown=bool(self.cool_var.get()))
        save_settings(st)
        s.plan = dict(DEFAULT_PLAN, model=st["model"], steps=steps, repeats=st["repeats"],
                      sustained_runs=st["sustained"], cooldown=st["cooldown"],
                      custom_question=st.get("question", ""), lang=st.get("lang") or "de")
        s.fair_notes = notes
        s.run_devs = devs
        s.seen = {d["key"]: 0 for d in devs}
        s.latest, s.summaries, s.folder = {}, [], None
        s.dev_steps = {d["key"]: {} for d in devs}
        s.step_summary = {}
        for sid in STEP_IDS:
            s.step_state[sid] = "wartet"
            self.draw_step(sid)
        for d in devs:
            if not d["runner"].start(s.plan):
                self.log(t("log.already", name=d["name"]), "warn")
        s.running = True
        s.t_start = time.time()
        self._start_text()
        self.render_devices()
        self.kpi_sig = self.cmp_sig = None

    # ================================================================ Laufende Aktualisierung
    def tick(self):
        if not self.alive:
            return
        if self.s.running:
            try:
                self.consume()
            except tk.TclError:
                pass
        self.after(500, self.tick)

    def short(self, d):
        first = d["name"].split()[0] if d["name"] else "?"
        others = [x["name"].split()[0] for x in self.s.run_devs if x is not d and x["name"]]
        return first if first not in others else d["name"][:14]

    def consume(self):
        s = self.s
        multi = len(s.run_devs) > 1
        changed = set()
        for d in s.run_devs:
            evs = d["runner"].poll(s.seen[d["key"]])
            s.seen[d["key"]] += len(evs)
            for e in evs:
                pre = f"{self.short(d)}: " if multi else ""
                if e["type"] == "sample":
                    s.latest[d["key"]] = e
                elif e["type"] == "log":
                    self.log(pre + e["msg"], e.get("level", "info"))
                elif e["type"] == "step":
                    s.dev_steps[d["key"]][e["step"]] = (e["status"], e.get("summary", ""))
                    changed.add(e["step"])
                elif e["type"] == "done":
                    for sid, (stt, summ) in list(s.dev_steps[d["key"]].items()):
                        if stt == "läuft":  # Lauf endete mitten im Schritt (Abbruch, Verbindung weg)
                            s.dev_steps[d["key"]][sid] = ("fehler", "")
                            changed.add(sid)
                    self.log(pre + t({"fertig": "log.done_ok", "abgebrochen": "log.done_abort"}.get(e["status"], "log.done_err")),
                             "ok" if e["status"] == "fertig" else "warn")
        for sid in changed:
            states = [s.dev_steps[d["key"]].get(sid, ("wartet", "")) for d in s.run_devs]
            ss = [x for x, _ in states]
            st = ("fehler" if "fehler" in ss else "fertig" if all(x == "fertig" for x in ss)
                  else "läuft" if ("läuft" in ss or "fertig" in ss) else "wartet")
            s.step_state[sid] = st
            s.step_summary[sid] = [v for _, v in states if v]
            self.draw_step(sid)
        s.summaries = [summarize(d["runner"].poll(0)) for d in s.run_devs]
        for sm, d in zip(s.summaries, s.run_devs):
            sm["name"] = d["name"]
        self.refresh_results()
        el = int(time.time() - s.t_start)
        on = [x for x in STEP_IDS if s.step_on[x]]
        done = sum(1 for x in on if s.step_state[x] in ("fertig", "fehler"))
        self.status_lbl.configure(text=t("status.running", time=f"{el // 60:02d}:{el % 60:02d}",
                                         n=min(done + 1, len(on)), total=len(on)))
        if all(not d["runner"].running and any(e["type"] == "done" for e in d["runner"].poll(0)) for d in s.run_devs):
            self.finish()

    def finish(self):
        s = self.s
        s.running = False
        self._start_text()
        self.refresh_results(force=True)
        try:
            cfg = dict(self.cost_cfg(), mode=getattr(s, "cost_mode", "total"))
            s.folder, s.report_name = write_report(s.summaries, s.fair_notes, s.plan, cost_cfg=cfg)
            self.log(t("log.report_saved", path=s.folder.replace(os.path.expanduser("~"), "~")), "ok")
            self.status_lbl.configure(text=t("status.done"))
        except Exception as e:  # noqa
            self.log(t("log.report_failed", err=e), "error")
            self.status_lbl.configure(text=t("status.ready"))

    def refresh_results(self, force=False):
        cfg = self.cost_cfg()
        self.s.cost_mode = apply_costs(self.s.summaries, cfg["price"], self.app.settings.get("device_costs", {}))
        if force:
            self.cmp_sig = None
        self.render_kpis()
        self.draw_chart()
        self.draw_timing()
        self.render_compare()

    # ================================================================ KPIs
    def render_kpis(self):
        devs = (self.s.run_devs if self.s.running or self.s.summaries else self.active()) or []
        sig = tuple(d["key"] for d in devs)
        f = self.f
        if sig != self.kpi_sig:
            self.kpi_sig = sig
            for key, k in self.kpis.items():
                for w in k["vals"].winfo_children():
                    w.destroy()
                k["rows"] = []
                shown = devs[:3] or [None]
                big = len(shown) == 1
                for i, d in enumerate(shown):
                    r = ctk.CTkFrame(k["vals"], fg_color="transparent", height=36 if big else 22)
                    r.pack(fill="x", anchor="w")
                    v = ctk.CTkLabel(r, text="–", font=f.kpi if big else f.kpi2, text_color=TEXT, height=34 if big else 20)
                    v.pack(side="left")
                    unit = k["unit"] if key != "cost" else self.app.settings.get("currency", "€")
                    u = ctk.CTkLabel(r, text=" " + unit, font=f.unit, text_color=color(i) if not big else k["color"],
                                     height=20)
                    u.pack(side="left", pady=(8, 0) if big else 0)
                    n = None
                    if not big and d:
                        n = ctk.CTkLabel(r, text=self.short(d) if self.s.run_devs else d["name"].split()[0],
                                         font=f.tiny, text_color=color(i), height=18)
                        n.pack(side="right")
                    k["rows"].append((v, u, n, d))
                if len(devs) > 3:
                    ctk.CTkLabel(k["vals"], text=f"+{len(devs) - 3}", font=f.tiny, text_color=DIM, height=14).pack(anchor="w")
        price = self.app.settings.get("price") or 0
        sums = {sm["name"]: sm for sm in self.s.summaries}
        for key, k in self.kpis.items():
            first = None
            for v, u, n, d in k["rows"]:
                smp = self.s.latest.get(d["key"], {}) if d else {}
                if key == "cost":
                    val = live_cost(smp.get("power_w"), smp.get("tps"), price)
                    if val is None and d and d["name"] in sums:
                        val = sums[d["name"]].get("cost_mtok")
                    txt = "–" if val is None else num(val, 2 if val >= 0.1 else 3)
                else:
                    val = {"tps": smp.get("tps"), "power": smp.get("power_w"), "temp": smp.get("temp_c"),
                           "clock": smp.get("clock_mhz")}[key]
                    if val in (None, 0) and key == "tps":
                        txt = "–"
                    elif val is None:
                        txt = "–"
                    elif key in ("temp", "clock"):
                        txt = num(val, 0)
                    else:
                        txt = num(val, 1)
                    if val and first is None and k["max"]:
                        first = min(1, val / k["max"])
                if v.cget("text") != txt:
                    v.configure(text=txt)
            if k["max"]:
                k["bar"].set(first or 0)

    # ================================================================ Zeichnen
    def set_metric(self, label):
        self.s.metric = self.metric_map[label]
        self.draw_chart()

    def draw_chart(self):
        c = self.chart
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 60 or H < 60:
            return
        L, R, T, B = 50, 16, 14, 32
        m = self.s.metric
        series = []
        for i, sm in enumerate(self.s.summaries):
            pts = [(x["t"], x.get(m)) for x in sm["samples"] if x.get(m) is not None]
            series.append((color(i), pts, sm["samples"]))
        vals = [v for _, p, _ in series for _, v in p]
        tmax = max([x for _, p, _ in series for x, _ in p] + [60])
        vmax = max(vals + [{"tps": 20, "power_w": 50, "temp_c": 100, "clock_mhz": 2000}[m]]) * 1.1
        X = lambda x: L + (W - L - R) * x / tmax
        Y = lambda v: T + (H - T - B) * (1 - v / vmax)
        for i in range(5):
            v = vmax * i / 4
            c.create_line(L, Y(v), W - R, Y(v), fill=LINE)
            c.create_text(L - 8, Y(v), text=f"{v:.0f}", fill=DIM, anchor="e", font=self.f.tiny)
        if not series or not vals:
            c.create_text(W / 2, H / 2, text=t("chart.empty"), fill=DIM, font=self.f.txt)
            return
        last, start = None, 0
        for x in series[0][2] + [{"t": tmax, "phase": None}]:
            ph = x.get("phase")
            if ph != last:
                if last:
                    xa, xb = X(start), X(x["t"])
                    c.create_line(xa, T, xa, H - B, fill="#25303C", dash=(3, 3))
                    if xb - xa > 70:
                        c.create_text((xa + xb) / 2, H - B + 15, text=phase(last), fill=DIM, font=self.f.tiny)
                last, start = ph, x["t"]
        for col, pts, _ in series:
            if len(pts) > 1:
                flat = [v for x, val in pts for v in (X(x), Y(val))]
                c.create_line(*flat, fill=col, width=2.5)
                c.create_oval(X(pts[-1][0]) - 4, Y(pts[-1][1]) - 4, X(pts[-1][0]) + 4, Y(pts[-1][1]) + 4,
                              fill=col, outline=col)

    def draw_timing(self):
        c = self.timing
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 60:
            return
        f = self.f
        rows = []
        for i, sm in enumerate(self.s.summaries):
            res = [r for k, r in sm["results"].items() if k in ("strom", "lang", "eigene")]
            res += [r for k in ("kurz", "dauerlast") if k in sm["results"] for r in sm["results"][k]["runs"][-1:]]
            if res:
                rows.append((sm["name"], color(i), res[-1]))
        if not rows:
            c.create_text(W / 2, H / 2, text=t("timing.empty"), fill=DIM, font=f.txt)
            return
        parts = [(t("timing.load"), "load_s", BLUE), (t("timing.prompt"), "prompt_s", VIOLET),
                 (t("timing.eval"), "eval_s", GREEN)]
        multi = len(rows) > 1
        y = 6
        if multi:
            x = 0
            for label, _, col in parts:
                c.create_oval(x, y + 4, x + 8, y + 12, fill=col, outline="")
                c.create_text(x + 14, y + 8, text=label, fill=GREY, anchor="w", font=f.tiny)
                x += 14 + f.tiny.measure(label) + 16
            y += 28
        for name, col, r in rows[:5]:
            total = sum(r.get(k, 0) for _, k, _ in parts) or 1
            if multi:
                c.create_text(0, y, text=name, fill=col, anchor="nw", font=f.bold)
                c.create_text(W - 2, y, text=f"{num(r.get('total_s', 0))} s", fill=TEXT, anchor="ne", font=f.bold)
                y += 22
            x = 0
            for _, k, pc in parts:
                w = max((W - 4) * r.get(k, 0) / total, 3 if r.get(k) else 0)
                c.create_rectangle(x, y, x + w - 2, y + 16, fill=pc, outline="")
                x += w
            y += 26
            if multi:
                continue
            for label, k, pc in parts:
                c.create_oval(2, y + 4, 10, y + 12, fill=pc, outline="")
                c.create_text(18, y + 8, text=label, fill=GREY, anchor="w", font=f.small)
                c.create_text(W - 2, y + 8, text=f"{num(r.get(k, 0))} s", fill=TEXT, anchor="e", font=f.bold)
                y += 24
            c.create_line(0, y + 2, W, y + 2, fill=LINE)
            c.create_text(0, y + 15, text=t("timing.total"), fill=TEXT, anchor="w", font=f.bold)
            c.create_text(W - 2, y + 15, text=f"{num(r.get('total_s', 0))} s", fill=col, anchor="e", font=f.bold)

    def render_compare(self):
        sums = self.s.summaries
        cur = self.app.settings.get("currency", "€")
        rows = compare(sums, getattr(self.s, "cost_mode", "total")) if sums else []
        sig = (tuple(s["name"] for s in sums), tuple((r["key"], tuple(r["values"]), r["best"]) for r in rows), cur)
        if sig == self.cmp_sig:
            return  # nichts geändert: nicht neu zeichnen (verhindert Flackern)
        self.cmp_sig = sig
        g = self.cmp
        for w in g.winfo_children():
            w.destroy()
        f = self.f
        if not sums:
            ctk.CTkLabel(g, text=t("compare.empty"), font=f.txt, text_color=DIM).pack(pady=30)
            return
        g.columnconfigure(0, weight=3)
        ctk.CTkLabel(g, text=t("compare.metric"), font=f.tiny, text_color=DIM, anchor="w").grid(row=0, column=0, sticky="w", padx=8)
        for i, sm in enumerate(sums):
            g.columnconfigure(i + 1, weight=2)
            ctk.CTkLabel(g, text=sm["name"][:18], font=f.tiny, text_color=color(i), anchor="w").grid(
                row=0, column=i + 1, sticky="w")
        ri = 1
        for r in rows:
            if all(v is None for v in r["values"]):
                continue
            ctk.CTkFrame(g, fg_color=LINE, height=1).grid(row=ri, column=0, columnspan=len(sums) + 1, sticky="ew", padx=4)
            ctk.CTkLabel(g, text=r["label"], font=f.txt, text_color=GREY, anchor="w", height=26).grid(
                row=ri + 1, column=0, sticky="w", padx=8)
            for i, v in enumerate(r["values"]):
                ctk.CTkLabel(g, text=fmt(v, r["unit"], r["key"], cur), font=f.bold, height=26,
                             text_color=GREEN if r["best"] == i else TEXT, anchor="w").grid(row=ri + 1, column=i + 1, sticky="w")
            ri += 2

    # ================================================================ Protokoll & Dateien
    def log(self, msg, level="info"):
        """Thread-sicher: darf aus Hintergrund-Threads aufgerufen werden."""
        ts = time.strftime("%H:%M:%S  ")
        self.s.log_items.append((ts, msg, level))
        try:
            self.app.root.after(0, lambda: self.app.view_call("_log_insert", ts, msg, level))
        except (RuntimeError, tk.TclError):
            pass

    def _log_insert(self, ts, msg, level):
        tb = self.log_txt
        tb.configure(state="normal")
        tb._textbox.insert("end", ts, "time")
        tb._textbox.insert("end", msg + "\n", level if level in ("warn", "error", "ok") else "info")
        tb.see("end")
        tb.configure(state="disabled")

    def _need_folder(self):
        if not self.s.folder:
            message(self.app.root, self.f, t("btn.report"), t("dlg.no_report"))
            return False
        return True

    def open_report(self):
        if self._need_folder():
            webbrowser.open(pathlib.Path(self.s.folder, self.s.report_name).resolve().as_uri())

    def open_csv(self):
        if self._need_folder():
            for n in ("messpunkte.csv", "data_points.csv"):
                p = os.path.join(self.s.folder, n)
                if os.path.exists(p):
                    return open_path(p)

    def open_folder(self):
        if self._need_folder():
            open_path(self.s.folder)

    # ================================================================ Sprache & Tour
    def switch_lang(self, v):
        if self.s.running:
            message(self.app.root, self.f, "TokenMultiMeter", t("dlg.busy"))
            return self.app.rebuild()
        self.app.settings["lang"] = "en" if v == "EN" else "de"
        set_lang(self.app.settings["lang"])
        save_settings(self.app.settings)
        self.app.rebuild()

    def start_tutorial(self):
        Tour(self.app, self)


class Tour:
    """Einführung: einmalig beim ersten Start, danach nur auf Wunsch."""

    def __init__(self, app, view):
        self.app, self.view = app, view
        self.steps = tutorial()
        self.i = 0
        self.win = None
        Tooltip.active = False
        self.show()

    def _hl(self, area, on):
        w = self.view.areas.get(area)
        if w is not None:
            highlight(w, on)

    def show(self):
        f = self.app.f
        if self.win:
            self.win.destroy()
        for a, _, _ in self.steps:
            self._hl(a, False)
        area, title, text = self.steps[self.i]
        self._hl(area, True)
        root = self.app.root
        root.update_idletasks()
        target = self.view.areas[area]
        win = self.win = tk.Toplevel(root)
        win.wm_overrideredirect(True)
        win.configure(bg=AMBER)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass
        box = ctk.CTkFrame(win, fg_color="#1E252F", corner_radius=0)
        box.pack(padx=2, pady=2)
        ctk.CTkLabel(box, text=t("wiz.step", n=self.i + 1, total=len(self.steps)), font=f.tiny, text_color=AMBER).pack(
            anchor="w", padx=20, pady=(16, 0))
        ctk.CTkLabel(box, text=title, font=f.h2, text_color=TEXT).pack(anchor="w", padx=20, pady=(2, 6))
        ctk.CTkLabel(box, text=text, font=f.txt, text_color=GREY, wraplength=360, justify="left").pack(anchor="w", padx=20)
        bar = ctk.CTkProgressBar(box, height=4, progress_color=AMBER, fg_color=LINE, width=360)
        bar.set((self.i + 1) / len(self.steps))
        bar.pack(anchor="w", padx=20, pady=(14, 10))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkButton(row, text="✕", width=30, fg_color="transparent", hover_color=LINE, text_color=DIM,
                      command=self.end).pack(side="left")
        last = self.i == len(self.steps) - 1
        ctk.CTkButton(row, text=t("wiz.finish") if last else t("wiz.next"), fg_color=AMBER, hover_color="#D98A09",
                      text_color=BG, font=f.bold, width=100, command=self.next).pack(side="right")
        if self.i:
            ghost_button(row, t("wiz.back"), self.back, f, width=90).pack(side="right", padx=6)
        win.update_idletasks()
        ww, wh = win.winfo_width(), win.winfo_height()
        tx, ty, tw, th = target.winfo_rootx(), target.winfo_rooty(), target.winfo_width(), target.winfo_height()
        rx, ry, rw, rh = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
        if area == "header":
            x, y = rx + (rw - ww) // 2, ry + rh // 3
        elif area == "help":
            x, y = tx + tw - ww, ty + th + 14
        elif tx + tw + ww + 16 < rx + rw:
            x, y = tx + tw + 16, ty + 10
        elif tx - ww - 16 > rx:
            x, y = tx - ww - 16, ty + 10
        else:
            x = tx + (tw - ww) // 2
            y = ty - wh - 16 if ty - wh - 16 > ry else ty + th + 16
        x = max(rx + 10, min(x, rx + rw - ww - 10))
        y = max(ry + 10, min(y, ry + rh - wh - 10))
        win.wm_geometry(f"+{int(x)}+{int(y)}")
        win.bind("<Escape>", lambda e: self.end())

    def next(self):
        if self.i >= len(self.steps) - 1:
            return self.end()
        self.i += 1
        self.show()

    def back(self):
        self.i = max(0, self.i - 1)
        self.show()

    def end(self):
        if self.win:
            self.win.destroy()
        for a, _, _ in self.steps:
            self._hl(a, False)
        Tooltip.active = True
        self.app.settings["tutorial_done"] = True
        save_settings(self.app.settings)
