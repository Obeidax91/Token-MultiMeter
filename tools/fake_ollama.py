"""Nachgebauter Ollama-Server zum Testen ohne echtes Modell.

python tools/fake_ollama.py --port 11500 --tps 15
"""
import argparse
import json
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=11500)
ap.add_argument("--tps", type=float, default=15)
ap.add_argument("--prefill", type=float, default=400)
ap.add_argument("--load", type=float, default=2.0)
ap.add_argument("--version", default="0.13.2")
ap.add_argument("--throttle", type=float, default=0.0, help="Tempoverlust je langer Antwort")
a = ap.parse_args()
loaded = set()
long_runs = [0]


class H(BaseHTTPRequestHandler):
    def log_message(self, *x):
        pass

    def j(self, o):
        b = json.dumps(o).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/api/version":
            return self.j({"version": a.version})
        if self.path == "/api/tags":
            return self.j({"models": [{"name": "qwen3:14b", "digest": "bdbd181c33f2", "size": 9276198565,
                                       "details": {"parameter_size": "14.8B", "quantization_level": "Q4_K_M"}}]})
        if self.path == "/api/ps":
            return self.j({"models": [{"name": m} for m in loaded]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        m = d.get("model")
        if d.get("keep_alive") == 0:
            loaded.discard(m)
            return self.j({"done": True})
        load = 0
        if m not in loaded:
            time.sleep(a.load)
            load = a.load
            loaded.add(m)
        prompt = d.get("prompt", "")
        if not prompt:
            return self.j({"done": True, "load_duration": int(load * 1e9)})
        ptok = max(1, int(len(prompt.split()) * 1.4))
        pdur = ptok / a.prefill
        time.sleep(pdur)
        n = min(d.get("options", {}).get("num_predict", 100), 120)
        tps = a.tps
        if d.get("options", {}).get("num_predict", 0) >= 500:
            tps = a.tps * max(0.3, 1 - a.throttle * long_runs[0])
            long_runs[0] += 1
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        t = time.time()
        for i in range(n):
            time.sleep(1 / (tps * random.uniform(0.95, 1.05)))
            self.wfile.write(json.dumps({"response": "x ", "done": False}).encode() + b"\n")
        ed = time.time() - t
        self.wfile.write(json.dumps({"done": True, "total_duration": int((load + pdur + ed) * 1e9),
                                     "load_duration": int(load * 1e9), "prompt_eval_count": ptok,
                                     "prompt_eval_duration": int(pdur * 1e9), "eval_count": n,
                                     "eval_duration": int(ed * 1e9)}).encode() + b"\n")


ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
