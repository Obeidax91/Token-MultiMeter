"""TokenMultiMeter – faire Messungen lokaler Sprachmodelle / fair benchmarks for local LLMs (Ollama).

  TokenMultiMeter                     Start mit Rollenwahl (Zentrale oder Helfer)
  TokenMultiMeter --zentrale          direkt als Zentrale            / control center
  TokenMultiMeter --helfer            direkt als Helfer mit Fenster  / helper with window
  TokenMultiMeter --helfer --konsole  Helfer ohne Fenster (SSH)      / headless helper
  TokenMultiMeter --cli               Messung ohne Oberfläche        / measurement without UI
"""
import argparse
import getpass
import os
import sys
import time

if sys.platform.startswith("linux"):
    # CustomTkinter legt seine Schrift in ~/.fonts ab; fehlt der Ordner, wird die Darstellung unsauber.
    try:
        os.makedirs(os.path.expanduser("~/.fonts"), exist_ok=True)
    except OSError:
        pass


def ask_mac_password():
    from tmm_app import systeminfo
    from tmm_app.sensors import MacBackend
    if systeminfo.SYSTEM != "Darwin" or not MacBackend.needs_password():
        return None
    return getpass.getpass("Admin password for power measurement (Enter = none): ") or None


def run_cli(args):
    from tmm_app.analysis import apply_costs, fairness, summarize
    from tmm_app.gui.theme import load_settings
    from tmm_app.i18n import set_lang, t
    from tmm_app.report import write_report
    from tmm_app.runner import DEFAULT_PLAN, LocalRunner

    st = load_settings()
    set_lang(st.get("lang") or "de")
    runner = LocalRunner(args.ollama, ask_mac_password(), args.name)
    plan = dict(DEFAULT_PLAN, model=args.model, lang=st.get("lang") or "de")
    if args.schnell:
        plan.update(repeats=1, sustained_runs=2, cooldown_s=3, phase_s=5)
    ok, notes = fairness([runner.describe()], plan["model"])
    for level, msg in notes:
        print(f"[{level}] {msg}")
    if not ok:
        sys.exit(1)
    runner.start(plan)
    seen = 0
    try:
        while True:
            for e in runner.poll(seen):
                if e["type"] == "log":
                    print(f"{e['t']:7.1f}s  {e['msg']}")
                elif e["type"] == "step":
                    print(f"{e['t']:7.1f}s  ▸ {t('step.' + e['step'])}: {e['status']}")
            seen = len(runner.events)
            if not runner.running and any(e["type"] == "done" for e in runner.events):
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        runner.stop()
        while runner.running:
            time.sleep(0.3)
    s = summarize(runner.events)
    apply_costs([s], st.get("price") or 0, st.get("device_costs", {}))
    folder, name = write_report([s], notes, plan, cost_cfg={"price": st.get("price") or 0,
                                                           "currency": st.get("currency", "€"), "cloud": st.get("cloud")})
    print(f"\n{folder}")


def main():
    ap = argparse.ArgumentParser(prog="tokenmultimeter", description="TokenMultiMeter – fair benchmarks for local LLMs (Ollama)")
    ap.add_argument("--central", "--zentrale", dest="zentrale", action="store_true", help="als Zentrale starten / start as control center")
    ap.add_argument("--helper", "--helfer", dest="helfer", action="store_true", help="als Helfer starten / start as helper")
    ap.add_argument("--console", "--konsole", dest="konsole", action="store_true", help="Helfer ohne Fenster / helper without window")
    ap.add_argument("--cli", action="store_true", help="Messung ohne Oberfläche / measurement without UI")
    ap.add_argument("--name", help="Gerätename / device name, e.g. 'MacBook Air M4'")
    ap.add_argument("--model", default="qwen3:14b")
    ap.add_argument("--ollama", help="Ollama-URL, default http://127.0.0.1:11434")
    ap.add_argument("--code", help="fester Helfer-Code / fixed helper code")
    ap.add_argument("--quick", "--schnell", dest="schnell", action="store_true", help="kurzer Probelauf / quick trial")
    args, _ = ap.parse_known_args()  # unbekannte Argumente (z. B. von macOS) ignorieren

    if args.cli:
        return run_cli(args)
    if args.helfer and args.konsole:
        from tmm_app.remote import run_helper_console
        return run_helper_console(args.name, ask_mac_password(), code=args.code, ollama_url=args.ollama)
    from tmm_app.gui.app import main as gui_main
    gui_main(args, "helper" if args.helfer else "central" if args.zentrale else None)


if __name__ == "__main__":
    main()
