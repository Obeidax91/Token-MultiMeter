"""Helfer (läuft auf jedem zu messenden Rechner) und Zentrale (findet und steuert Helfer).
Helper (runs on every measured computer) and control center (finds and controls helpers).

Helfer:   HTTP auf Port 8765, meldet sich per UDP-Broadcast auf Port 8766.
Schutz:   4-stelliger Code, den der Helfer anzeigt und die Zentrale einmal eingibt.
"""
import json
import random
import socket
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .i18n import t
from .runner import LocalRunner

HTTP_PORT = 8765
UDP_PORT = 8766
APP = "tokenmultimeter"


# ---------------------------------------------------------------- Helfer
class Helper:
    """Helfer-Dienst: HTTP-Server + Ankündigung im Netz. Läuft in Hintergrund-Threads."""

    def __init__(self, display_name=None, mac_password=None, port=HTTP_PORT, code=None, ollama_url=None):
        self.runner = LocalRunner(ollama_url, mac_password=mac_password, display_name=display_name)
        self.code = code or f"{random.randint(0, 9999):04d}"
        self.name = self.runner.info["display_name"]
        self.port = port
        self.ip = local_ip()
        self._stop = threading.Event()
        self.server = None
        self.on_event = None  # Rückruf für die Oberfläche: on_event("started"/"stopped")

    def start(self):
        helper = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj, status=200):
                body = json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _authorized(self, given):
                if given != helper.code:
                    self._send({"error": "code"}, 403)
                    return False
                return True

            def do_GET(self):
                u = urlparse(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                if u.path == "/hello":
                    return self._send({"app": APP, "name": helper.name})
                if not self._authorized(q.get("code")):
                    return
                if u.path == "/info":
                    return self._send(helper.runner.describe())
                if u.path == "/events":
                    since = int(q.get("since", 0))
                    return self._send({"events": helper.runner.poll(since), "running": helper.runner.running,
                                       "count": len(helper.runner.events)})
                self._send({"error": "unknown"}, 404)

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(n) or b"{}")
                if not self._authorized(data.get("code")):
                    return
                if self.path == "/start":
                    ok = helper.runner.start(data.get("plan", {}))
                    if ok and helper.on_event:
                        helper.on_event("started")
                    return self._send({"ok": ok})
                if self.path == "/stop":
                    helper.runner.stop()
                    return self._send({"ok": True})
                if self.path == "/pull":
                    threading.Thread(target=helper.runner.ollama.pull, args=(data["model"],), daemon=True).start()
                    return self._send({"ok": True})
                self._send({"error": "unknown"}, 404)

        self.server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)  # OSError wenn Port belegt
        from .awake import keep_awake
        keep_awake()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        threading.Thread(target=self._announce, daemon=True).start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _announce(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        while not self._stop.is_set():
            msg = json.dumps({"app": APP, "name": self.name, "port": self.port}).encode()
            try:
                s.sendto(msg, ("<broadcast>", UDP_PORT))
            except OSError:
                pass
            self._stop.wait(2)

    def _watch(self):
        was = False
        while not self._stop.is_set():
            now = self.runner.running
            if was and not now and self.on_event:
                self.on_event("stopped")
            was = now
            self._stop.wait(0.5)

    def rename(self, name):
        self.name = name
        self.runner.info["display_name"] = name

    def stop(self):
        self._stop.set()
        self.runner.stop()
        if self.server:
            self.server.shutdown()
            self.server.server_close()


def run_helper_console(display_name=None, mac_password=None, port=HTTP_PORT, code=None, ollama_url=None):
    """Helfer ohne Oberfläche (Terminal/SSH)."""
    h = Helper(display_name, mac_password, port, code, ollama_url)
    h.start()
    print(f"""
  TokenMultiMeter · Helper
  ---------------
  Device: {h.name}
  Code:   {h.code}
  IP:     {h.ip}   Port: {h.port}

  Ready. Keep this window open. Stop with Ctrl+C.
""")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        h.stop()


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# ---------------------------------------------------------------- Zentrale
class Discovery:
    """Hört auf Helfer im Netz. found: {"ip:port": {"name", "ip", "port", "seen"}}"""

    def __init__(self):
        self.found = {}
        self._stop = threading.Event()

    def start(self):
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("", UDP_PORT))
        except OSError:
            return
        s.settimeout(1)
        own = local_ip()
        while not self._stop.is_set():
            try:
                data, (ip, _) = s.recvfrom(2048)
                msg = json.loads(data)
            except (socket.timeout, ValueError):
                continue
            except OSError:
                break
            if msg.get("app") != APP or ip in (own, "127.0.0.1"):
                continue
            key = f"{ip}:{msg.get('port', HTTP_PORT)}"
            self.found[key] = {"name": msg.get("name", ip), "ip": ip,
                               "port": msg.get("port", HTTP_PORT), "seen": time.time()}

    def active(self, max_age=8):
        now = time.time()
        return {k: v for k, v in self.found.items() if now - v["seen"] < max_age}

    def stop(self):
        self._stop.set()


class RemoteError(Exception):
    pass


class RemoteRunner:
    """Gleiche Schnittstelle wie LocalRunner, spricht aber mit einem Helfer."""

    def __init__(self, ip, port, code):
        self.base = f"http://{ip}:{port}"
        self.code = code
        self.events = []
        self.running = False
        self._poller = None
        self.info = self.describe()

    def _get(self, path, **q):
        q["code"] = self.code
        qs = "&".join(f"{k}={v}" for k, v in q.items())
        try:
            with urllib.request.urlopen(f"{self.base}{path}?{qs}", timeout=6) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RemoteError(t("err.wrong_code") if e.code == 403 else str(e)) from e
        except OSError as e:
            raise RemoteError(t("err.unreachable", err=e)) from e

    def _post(self, path, **data):
        data["code"] = self.code
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read())
        except OSError as e:
            raise RemoteError(t("err.unreachable", err=e)) from e

    def describe(self):
        return self._get("/info")

    def poll(self, since=0):
        return self.events[since:]

    def start(self, plan):
        self.events = []
        ok = self._post("/start", plan=plan).get("ok")
        if ok:
            self.running = True
            self._poller = threading.Thread(target=self._poll_loop, daemon=True)
            self._poller.start()
        return ok

    def _poll_loop(self):
        """Holt laufend neue Ereignisse. Kurze Netz-Aussetzer (WLAN, Ruhezustand) werden überbrückt."""
        lost_since = None
        while True:
            try:
                r = self._get("/events", since=sum(1 for e in self.events if not e.get("local")))
                self.events.extend(r["events"])
                if lost_since is not None:
                    self._note("log", level="ok", msg=t("log.conn_back"))
                    lost_since = None
                if any(e["type"] == "done" for e in r["events"]):
                    break
                remote_n = sum(1 for e in self.events if not e.get("local"))
                if not r.get("running") and not r["events"] and remote_n and \
                        not any(e["type"] == "done" for e in self.events) and r.get("count", remote_n) < remote_n:
                    # Helfer wurde neu gestartet: der Lauf ist verloren
                    self._note("log", level="error", msg=t("log.helper_restarted"))
                    self._note("done", status="fehler")
                    break
            except RemoteError as e:
                now = time.time()
                if lost_since is None:
                    lost_since = now
                    self._note("log", level="warn", msg=t("log.conn_lost", err=e))
                elif now - lost_since > self.GRACE_S:
                    self._note("log", level="error", msg=t("log.conn_gave_up", s=self.GRACE_S))
                    self._note("done", status="fehler")
                    break
            time.sleep(1)
        self.running = False

    GRACE_S = 300  # so lange wird bei Verbindungsabbruch weiter versucht

    def _note(self, type_, **data):
        """Eigenes Ereignis der Zentrale (z. B. Verbindungsabbruch) in die Liste einfügen."""
        data.update({"i": len(self.events), "type": type_, "t": self.events[-1]["t"] if self.events else 0,
                     "local": True})
        self.events.append(data)

    def stop(self):
        try:
            self._post("/stop")
        except RemoteError:
            pass

    def pull(self, model):
        self._post("/pull", model=model)
