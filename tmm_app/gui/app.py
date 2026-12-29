"""Startpunkt der Oberfläche / GUI entry point."""
import sys
import tkinter as tk

import customtkinter as ctk

from .. import __version__
from ..i18n import set_lang
from ..remote import Discovery
from .theme import BG, Fonts, load_settings, resource, save_settings


class App:
    def __init__(self, args=None, role=None):
        self.args = args
        self.settings = load_settings()
        set_lang(self.settings.get("lang") or "de")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")
        self.root = ctk.CTk(fg_color=BG)
        self.root.title(f"TokenMultiMeter {__version__}")
        try:
            self._icon = tk.PhotoImage(file=resource("assets", "tokenmultimeter_256.png"))
            self.root.iconphoto(True, self._icon)
        except tk.TclError:
            pass
        self.f = Fonts()
        self.view = None
        self.help = None
        self.state = None
        self.discovery = None
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.bind("<F1>", lambda e: self.open_help("overview"))
        mod = "Command" if sys.platform == "darwin" else "Control"
        self.root.bind(f"<{mod}-Return>", lambda e: self.view_call("start_stop"))
        role = role or self.settings.get("role")
        if role == "central":
            self.start_central()
        elif role == "helper":
            self.start_helper()
        else:
            self.choose_role()

    # --- Ansichten
    def _show(self, view, geometry=None, minsize=None):
        if self.view is not None:
            self.view.destroy()
        self.view = view
        view.pack(fill="both", expand=True)
        if geometry:
            self.root.geometry(geometry)
        if minsize:
            self.root.minsize(*minsize)

    def choose_role(self):
        from .dialogs import RoleChooser

        def chosen(role):
            save_settings(self.settings)
            self.start_central() if role == "central" else self.start_helper()
        self._show(RoleChooser(self.root, self.f, self.settings, chosen), "820x560", (760, 520))

    def start_central(self):
        if not self.settings.get("wizard_done"):
            from .dialogs import Wizard

            def done():
                set_lang(self.settings["lang"])
                save_settings(self.settings)
                self.start_central()
            return self._show(Wizard(self.root, self.f, self.settings, done), "1440x900", (1240, 780))
        from .central import CentralView, State, Tour
        if self.discovery is None:
            self.discovery = Discovery()
            self.discovery.start()
        self.state = self.state or State()
        self._show(CentralView(self, self.state), "1440x900", (1240, 780))
        if not self.settings.get("tutorial_done"):
            self.root.after(900, lambda: Tour(self, self.view))

    def start_helper(self):
        from .helper_window import HelperView
        self._show(HelperView(self), "560x720", (500, 620))

    def rebuild(self):
        """Nach Sprachwechsel alles neu aufbauen, Zustand bleibt erhalten."""
        if self.help is not None:
            try:
                self.help.destroy()
            except tk.TclError:
                pass
            self.help = None
        from .central import CentralView
        if isinstance(self.view, CentralView):
            self._show(CentralView(self, self.state))

    def view_call(self, name, *args):
        """Ruft eine Methode der aktuell sichtbaren Ansicht auf (sicher nach Neuaufbau)."""
        v = self.view
        if v is not None and getattr(v, "alive", True) and hasattr(v, name):
            try:
                getattr(v, name)(*args)
            except tk.TclError:
                pass

    def open_help(self, chapter="overview"):
        from .help_window import HelpWindow
        try:
            if self.help is not None and self.help.winfo_exists():
                self.help.show(chapter)
                self.help.lift()
                self.help.focus_force()
                return
        except tk.TclError:
            pass
        self.help = HelpWindow(self, chapter)

    def quit(self):
        save_settings(self.settings)
        try:
            if hasattr(self.view, "close"):
                self.view.close()
            if self.state:
                for d in self.state.devices:
                    if d.get("runner") and getattr(d["runner"], "running", False):
                        d["runner"].stop()
            if self.discovery:
                self.discovery.stop()
        finally:
            self.root.destroy()

    def run(self):
        self.root.mainloop()


def main(args=None, role=None):
    App(args, role).run()
