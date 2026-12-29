"""Der Testablauf auf einem Rechner (lokal oder im Helfer)."""
import threading
import time
import uuid

from . import systeminfo
from .i18n import set_lang, t
from .ollama import Ollama, OllamaError, OllamaUnreachable
from .sensors import Sampler, pick_backend

STEP_IDS = ["speicher", "laden", "kurz", "lang", "strom", "dauerlast", "eigene"]


def step_name(sid):
    return t("step." + sid)

SHORT_Q = "Erkläre in drei Sätzen, was ein Transformator ist."
ESSAY_Q = "Schreibe einen ausführlichen Text von etwa 400 Wörtern über die Geschichte der Elektrotechnik."
PARA = ("Die Instandhaltung elektrischer Anlagen umfasst Inspektion, Wartung und Instandsetzung. "
        "Bei der Inspektion wird der Ist-Zustand festgestellt, etwa durch Sichtprüfung, Messung des "
        "Isolationswiderstands und Kontrolle der Schutzleiterverbindungen. Die Wartung erhält den "
        "Soll-Zustand, zum Beispiel durch Reinigung, Nachziehen von Klemmen und Austausch von Lüfterfiltern. ")


def long_text(words=2400):
    """Langer Text mit eindeutigem Anfang, damit Ollama nichts aus dem Zwischenspeicher nimmt."""
    n = max(1, words // len(PARA.split()))
    body = "".join(f"Abschnitt {i + 1}: {PARA}" for i in range(n))
    return (f"Messung {uuid.uuid4().hex[:8]}. Lies den folgenden Text und fasse ihn in fünf Punkten "
            f"zusammen.\n\n{body}")


DEFAULT_PLAN = {
    "model": "qwen3:14b",
    "steps": [s for s in STEP_IDS if s != "eigene"],
    "lang": "de",
    "repeats": 3,
    "sustained_runs": 5,
    "cooldown": True,
    "cooldown_s": 30,
    "phase_s": 30,
    "num_ctx": 8192,
    "custom_question": "",
}


class LocalRunner:
    """Führt einen Testplan aus und schreibt alles als Ereignisliste mit."""

    def __init__(self, ollama_url=None, mac_password=None, display_name=None):
        self.ollama = Ollama(ollama_url) if ollama_url else Ollama()
        self.mac_password = mac_password
        self.events = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.running = False
        self.phase = ""
        self.live_tps = 0.0
        self.info = systeminfo.detect()
        if display_name:
            self.info["display_name"] = display_name
        self.t0 = time.time()

    # --- Ereignisse ---------------------------------------------------
    def emit(self, type_, **data):
        with self._lock:
            data.update({"i": len(self.events), "type": type_,
                         "t": round(time.time() - self.t0, 1)})
            self.events.append(data)

    def log(self, msg, level="info"):
        self.emit("log", msg=msg, level=level)

    def poll(self, since=0):
        with self._lock:
            return self.events[since:]

    def describe(self):
        """Gerät + Ollama-Stand für Erkennung und Fairness-Prüfung."""
        d = dict(self.info)
        from . import __version__
        d["app_version"] = __version__
        try:
            d["ollama_version"] = self.ollama.version()
            d["models"] = self.ollama.models()
        except OllamaError as e:
            d["ollama_version"], d["models"], d["ollama_error"] = None, [], str(e)
        b = pick_backend()
        d["sensor"] = b.name
        d["measures"] = b.measures
        d.update(systeminfo.memory())
        d["cpu_load"] = systeminfo.cpu_load()
        return d

    # --- Steuerung ----------------------------------------------------
    def start(self, plan):
        if self.running:
            return False
        self.plan = {**DEFAULT_PLAN, **plan}
        from .awake import keep_awake
        keep_awake()
        set_lang(self.plan.get("lang", "de"))
        self.events, self.t0 = [], time.time()
        self._stop.clear()
        self.running = True
        threading.Thread(target=self._run, daemon=True).start()
        return True

    def stop(self):
        self._stop.set()

    def _stopped(self):
        return self._stop.is_set()

    def _wait(self, seconds):
        end = time.time() + seconds
        while time.time() < end and not self._stopped():
            time.sleep(0.2)

    def _run(self):
        p = self.plan
        self.emit("info", device=self.describe(), plan=p)
        backend = pick_backend(self.mac_password)
        if not getattr(self, "keep_password", False):
            self.mac_password = None

        def on_sample(s):
            s["tps"] = round(self.live_tps, 1) if self.live_tps else 0
            self.emit("sample", **s)

        sampler = Sampler(backend, on_sample, lambda: self.phase)
        sampler.t0 = self.t0
        status = "fertig"
        try:
            sampler.start()
            if backend.measures:
                self.log(t("r.sensor", name=backend.name, what=", ".join(backend.measures)))
            else:
                self.log(t("r.no_sensor"), "warn")
            # sauberer Start: Modelle eines vorherigen (evtl. abgebrochenen) Laufs aus dem Speicher werfen
            try:
                loaded = [m.get("name") or m.get("model") for m in self.ollama.loaded()]
                if loaded:
                    self.ollama.unload_all()
                    self.log(t("r.unloaded", models=", ".join(loaded)))
            except OllamaError:
                pass
            first = True
            for step in p["steps"]:
                if self._stopped():
                    break
                if not first and p.get("cooldown") and step in ("lang", "strom", "dauerlast", "eigene"):
                    self.phase = "abkühlen"
                    self.log(t("r.cooldown", s=p["cooldown_s"]))
                    self._wait(p["cooldown_s"])
                first = False
                self.emit("step", step=step, status="läuft")
                try:
                    summary = getattr(self, "_step_" + step)()
                    self.emit("step", step=step, status="fertig", summary=summary or "")
                except InterruptedError:
                    break
                except OllamaError as e:
                    self.log(str(e), "error")
                    self.emit("step", step=step, status="fehler", summary="Fehler")
                    if isinstance(e, OllamaUnreachable):
                        status = "fehler"
                        break
            if self._stopped():
                status = "abgebrochen"
            if getattr(backend, "error", None):
                self.log(t("r." + backend.error), "warn")
        except Exception as e:  # damit die Zentrale nie hängen bleibt
            self.log(t("r.unexpected", err=e), "error")
            status = "fehler"
        finally:
            self.phase = ""
            self.live_tps = 0
            time.sleep(1.2)
            sampler.stop()
            self.running = False
            self.emit("done", status=status)

    # --- Hilfen -------------------------------------------------------
    def _opts(self, **extra):
        return {"num_ctx": self.plan["num_ctx"], "temperature": 0, "seed": 42, **extra}

    def _gen(self, prompt, label, num_predict):
        def on_tok(n, dt):
            if dt > 0.5:
                self.live_tps = n / dt
        try:
            r = self.ollama.generate(self.plan["model"], prompt, self._opts(num_predict=num_predict),
                                     on_token=on_tok, should_stop=self._stopped)
        finally:
            self.live_tps = 0
        r.pop("text", None)
        from .i18n import num
        self.log(t("r.gen", label=label, tps=num(r["eval_tps"]), pps=num(r["prompt_tps"], 0),
                   total=num(r["total_s"])))
        return r

    # --- Testschritte -------------------------------------------------
    def _step_speicher(self):
        d = self.describe()
        model = next((m for m in d.get("models", []) if m["name"] == self.plan["model"]), None)
        warn = []
        if d.get("ollama_error"):
            raise OllamaError(d["ollama_error"])
        if not model:
            warn.append(t("r.model_missing", model=self.plan["model"]))
        if d.get("swap_used_gb") and d["swap_used_gb"] > 0.5:
            warn.append(t("r.swap", gb=d["swap_used_gb"]))
        if model and d.get("ram_free_gb") and d["ram_free_gb"] * 1024 ** 3 < model["size"] * 1.1 \
                and not any(g.get("vram_gb") for g in d.get("gpus", [])):
            warn.append(t("r.low_mem"))
        if d.get("cpu_load") and d["cpu_load"] > 0.6:
            warn.append(t("r.busy", load=d["cpu_load"]))
        for w in warn:
            self.log(w, "warn")
        self.emit("result", step="speicher", data={
            "ram_gb": d.get("ram_gb"), "ram_free_gb": d.get("ram_free_gb"),
            "swap_used_gb": d.get("swap_used_gb"), "cpu_load": d.get("cpu_load"),
            "model_digest": model["digest"] if model else None, "warnings": warn})
        if not model:
            raise OllamaError(t("r.model_missing", model=self.plan["model"]))
        return "warn" if warn else ""

    def _step_laden(self):
        self.phase = "laden"
        self.ollama.unload_all()
        self._wait(3)
        t0 = time.time()
        load = self.ollama.load(self.plan["model"], self._opts())
        wall = time.time() - t0
        if load < 0.05:  # neuere Ollama-Versionen melden beim reinen Laden teils keine load_duration
            load = wall
        self.log(t("r.loaded", s=f"{load:.1f}"))
        self.emit("result", step="laden", data={"load_s": round(load, 2), "wall_s": round(wall, 2)})
        self.phase = ""
        return {"v": load, "u": "s"}

    def _step_kurz(self):
        self.phase = "kurze Frage"
        runs = []
        for i in range(int(self.plan["repeats"])):
            if self._stopped():
                raise InterruptedError
            runs.append(self._gen(f"({i + 1}) {SHORT_Q}", t("r.short", n=i + 1), 200))
        avg = sum(r["eval_tps"] for r in runs) / len(runs)
        self.emit("result", step="kurz", data={"runs": runs, "eval_tps": round(avg, 2)})
        self.phase = ""
        return {"v": avg, "u": "tok/s"}

    def _step_lang(self):
        self.phase = "langer Text"
        r = self._gen(long_text(), t("r.long"), 150)
        self.emit("result", step="lang", data=r)
        self.phase = ""
        return {"v": r["prompt_tps"], "u": "tok/s", "d": 0}

    def _step_strom(self):
        ps = self.plan["phase_s"]
        self.phase = "kein Modell"
        self.ollama.unload_all()
        self.log(t("r.p_none", s=ps))
        self._wait(ps)
        if self._stopped():
            raise InterruptedError
        self.ollama.load(self.plan["model"], self._opts())
        self.phase = "geladen, wartet"
        self.log(t("r.p_idle", s=ps))
        self._wait(ps)
        if self._stopped():
            raise InterruptedError
        self.phase = "antwortet"
        self.log(t("r.p_answer"))
        r = self._gen(ESSAY_Q, t("r.answer"), 500)
        self.emit("result", step="strom", data=r)
        self.phase = ""
        return ""

    def _step_dauerlast(self):
        runs = []
        for i in range(int(self.plan["sustained_runs"])):
            if self._stopped():
                raise InterruptedError
            self.phase = f"Dauerlast {i + 1}"
            runs.append(self._gen(f"({i + 1}) {ESSAY_Q}", t("r.run", n=i + 1), 700))
        drop = (1 - runs[-1]["eval_tps"] / runs[0]["eval_tps"]) * 100 if runs[0]["eval_tps"] else 0
        self.emit("result", step="dauerlast", data={"runs": runs, "drop_pct": round(drop, 1)})
        self.phase = ""
        return {"v": drop, "u": "drop"}

    def _step_eigene(self):
        q = (self.plan.get("custom_question") or "").strip()
        if not q:
            self.log(t("r.no_custom"))
            return "skipped"
        self.phase = "eigene Frage"
        r = self._gen(q, t("r.custom"), 600)
        self.emit("result", step="eigene", data={**r, "question": q})
        self.phase = ""
        return {"v": r["total_s"], "u": "s"}
