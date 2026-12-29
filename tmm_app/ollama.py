"""Kleiner Ollama-Client nur mit der Standardbibliothek."""
import json
import os
import time
import urllib.request
import urllib.error

DEFAULT_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
if not DEFAULT_URL.startswith("http"):
    DEFAULT_URL = "http://" + DEFAULT_URL


class OllamaError(Exception):
    pass


class OllamaUnreachable(OllamaError):
    """Ollama läuft nicht oder ist unter der Adresse nicht erreichbar."""


class Ollama:
    def __init__(self, url=DEFAULT_URL):
        self.url = url.rstrip("/")

    def _req(self, path, data=None, timeout=10):
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(self.url + path, data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.URLError as e:
            raise OllamaUnreachable(f"Ollama: {self.url} ({e.reason if hasattr(e, 'reason') else e})") from e

    def version(self):
        return self._req("/api/version").get("version", "?")

    def models(self):
        out = []
        for m in self._req("/api/tags").get("models", []):
            d = m.get("details", {})
            out.append({"name": m.get("name"), "digest": m.get("digest", ""),
                        "size": m.get("size", 0),
                        "parameter_size": d.get("parameter_size", ""),
                        "quantization": d.get("quantization_level", "")})
        return out

    def loaded(self):
        return self._req("/api/ps").get("models", [])

    def unload(self, model):
        try:
            self._req("/api/generate", {"model": model, "keep_alive": 0}, timeout=60)
        except OllamaError:
            pass

    def unload_all(self):
        for m in self.loaded():
            self.unload(m.get("name") or m.get("model"))

    def load(self, model, options=None):
        """Lädt das Modell ohne Antwort zu erzeugen. Gibt die Ladezeit in s zurück."""
        r = self._req("/api/generate", {"model": model, "prompt": "", "stream": False,
                                        "options": options or {}, "keep_alive": "30m"},
                      timeout=600)
        return r.get("load_duration", 0) / 1e9

    def pull(self, model, on_progress=None):
        req = urllib.request.Request(self.url + "/api/pull",
                                     data=json.dumps({"model": model}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3600) as r:
            for line in r:
                if line.strip() and on_progress:
                    on_progress(json.loads(line))

    def generate(self, model, prompt, options=None, on_token=None, should_stop=None):
        """Streamt eine Antwort. on_token(anzahl, sekunden_seit_erstem_token).

        Gibt die Kennzahlen von Ollama zurück (alle Zeiten in Sekunden).
        """
        payload = {"model": model, "prompt": prompt, "stream": True,
                   "options": options or {}, "keep_alive": "30m"}
        req = urllib.request.Request(self.url + "/api/generate",
                                     data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        t_start = time.time()
        t_first = None
        n = 0
        text = []
        final = {}
        try:
            with urllib.request.urlopen(req, timeout=1800) as r:
                for line in r:
                    if not line.strip():
                        continue
                    chunk = json.loads(line)
                    if "error" in chunk:
                        raise OllamaError(chunk["error"])
                    if chunk.get("response"):
                        if t_first is None:
                            t_first = time.time()
                        n += 1
                        text.append(chunk["response"])
                        if on_token:
                            on_token(n, time.time() - t_first)
                    if chunk.get("done"):
                        final = chunk
                        break
                    if should_stop and should_stop():
                        raise InterruptedError("abgebrochen")
        except urllib.error.URLError as e:
            raise OllamaUnreachable(f"Ollama: {self.url} ({e})") from e

        def s(key):
            return final.get(key, 0) / 1e9

        pe_n, ev_n = final.get("prompt_eval_count", 0), final.get("eval_count", n)
        pe_d, ev_d = s("prompt_eval_duration"), s("eval_duration")
        return {
            "total_s": s("total_duration") or time.time() - t_start,
            "load_s": s("load_duration"),
            "prompt_tokens": pe_n,
            "prompt_s": pe_d,
            "prompt_tps": pe_n / pe_d if pe_d else 0,
            "eval_tokens": ev_n,
            "eval_s": ev_d,
            "eval_tps": ev_n / ev_d if ev_d else 0,
            "first_token_s": (t_first - t_start) if t_first else 0,
            "text": "".join(text),
        }
