"""Eingebaute Bedienungsanleitung / built-in manual window."""
import customtkinter as ctk

from .. import __version__
from ..help_content import CHAPTERS
from ..i18n import lang, t
from .theme import AMBER, CARD, CARD_HI, CYAN, GREEN, GREY, LINE, PANEL, TEXT


class HelpWindow(ctk.CTkToplevel):
    def __init__(self, app, chapter="overview"):
        super().__init__(app.root)
        self.app = app
        self.title(f"TokenMultiMeter · {t('hdr.help')}")
        self.geometry("980x680")
        self.minsize(760, 500)
        self.configure(fg_color=PANEL)
        f = app.f
        nav = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, width=230)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        ctk.CTkLabel(nav, text="TOKENMULTIMETER", font=f.bold, text_color=CYAN).pack(anchor="w", padx=20, pady=(20, 0))
        ctk.CTkLabel(nav, text=t("hdr.help"), font=f.title, text_color=TEXT).pack(anchor="w", padx=20, pady=(0, 14))
        self.btns = {}
        i = 1 if lang() == "en" else 0
        for cid, title, _ in CHAPTERS:
            b = ctk.CTkButton(nav, text=title[i], anchor="w", height=34, corner_radius=8, font=f.txt,
                              fg_color="transparent", hover_color=CARD_HI, text_color=GREY,
                              command=lambda c=cid: self.show(c))
            b.pack(fill="x", padx=10, pady=1)
            self.btns[cid] = b
        ctk.CTkLabel(nav, text=f"TokenMultiMeter {__version__}", font=f.tiny, text_color=GREY).pack(side="bottom", pady=14)

        body = ctk.CTkFrame(self, fg_color=PANEL)
        body.pack(side="left", fill="both", expand=True)
        self.txt = ctk.CTkTextbox(body, fg_color=PANEL, text_color=TEXT, font=f.txt, wrap="word",
                                  border_width=0, activate_scrollbars=True)
        self.txt.pack(fill="both", expand=True, padx=(30, 10), pady=20)
        tb = self.txt._textbox
        tb.configure(spacing1=3, spacing3=3, padx=4, cursor="arrow")
        tb.tag_configure("h1", font=f.hero, foreground=TEXT, spacing3=10)
        tb.tag_configure("h2", font=f.h2, foreground=CYAN, spacing1=16, spacing3=4)
        tb.tag_configure("p", font=f.txt, foreground="#D5DAE1", lmargin1=0, lmargin2=0)
        tb.tag_configure("li", font=f.txt, foreground="#D5DAE1", lmargin1=8, lmargin2=24)
        tb.tag_configure("code", font=f.mono, foreground=GREEN, background=CARD, lmargin1=12, lmargin2=12)
        tb.tag_configure("note", font=f.txt, foreground=AMBER, lmargin1=8, lmargin2=8, spacing1=10)
        self.bind("<Escape>", lambda e: self.destroy())
        self.show(chapter)
        self.after(80, self.lift)

    def show(self, cid):
        i = 1 if lang() == "en" else 0
        ch = next((c for c in CHAPTERS if c[0] == cid), CHAPTERS[0])
        for k, b in self.btns.items():
            b.configure(fg_color=LINE if k == ch[0] else "transparent", text_color=TEXT if k == ch[0] else GREY)
        tb = self.txt._textbox
        tb.configure(state="normal")
        tb.delete("1.0", "end")
        tb.insert("end", ch[1][i] + "\n", "h1")
        for line in ch[2][i].splitlines():
            if not line.strip():
                tb.insert("end", "\n", "p")
            elif line.startswith("## "):
                tb.insert("end", line[3:] + "\n", "h2")
            elif line.startswith("• "):
                tb.insert("end", "•  " + line[2:] + "\n", "li")
            elif line.startswith("$ "):
                tb.insert("end", "  " + line[2:] + "  \n", "code")
            elif line.startswith("! "):
                tb.insert("end", "⚠  " + line[2:] + "\n", "note")
            else:
                tb.insert("end", line + "\n", "p")
        tb.configure(state="disabled")
        tb.yview_moveto(0)
