"""Zweisprachigkeit / bilingual UI: Deutsch + English.

t("key", **fmt) liefert den Text in der aktuellen Sprache.
"""
_lang = "de"


def set_lang(lang):
    global _lang
    _lang = "en" if lang == "en" else "de"


def lang():
    return _lang


def t(key, **kw):
    pair = T.get(key)
    if pair is None:
        return key
    s = pair[1] if _lang == "en" and len(pair) > 1 else pair[0]
    return s.format(**kw) if kw else s


def num(x, digits=1):
    """Zahl im Format der Sprache: 1.234,5 (de) bzw. 1,234.5 (en)."""
    s = f"{x:,.{digits}f}"
    if _lang == "de":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s


# Phasen sind intern feste Schlüssel, angezeigt wird die Übersetzung
PHASES = {"kein Modell": "ph.none", "geladen, wartet": "ph.idle", "antwortet": "ph.answer",
          "laden": "ph.load", "kurze Frage": "ph.short", "langer Text": "ph.long",
          "abkühlen": "ph.cool", "eigene Frage": "ph.custom"}


def phase(p):
    if not p:
        return ""
    if p.startswith("Dauerlast"):
        return t("ph.sustained", n=p.split()[-1])
    return t(PHASES[p]) if p in PHASES else p


T = {
    # --- Allgemein
    "app.tagline": ("faire Messungen lokaler KI-Modelle", "fair benchmarks for local AI models"),
    "ok": ("OK", "OK"), "cancel": ("Abbrechen", "Cancel"), "save": ("Speichern", "Save"),
    "close": ("Schließen", "Close"), "yes": ("Ja", "Yes"), "no": ("Nein", "No"),

    # --- Rollenwahl
    "role.title": ("Wie soll TokenMultiMeter starten?", "How should TokenMultiMeter start?"),
    "role.sub": ("Du kannst das bei jedem Start neu wählen.", "You can choose again on every start."),
    "role.central": ("Zentrale", "Control center"),
    "role.central_desc": ("Mit Oberfläche. Hier wählst du Tests und siehst alle Ergebnisse. "
                          "Misst diesen Rechner und beliebig viele Helfer im Netz.",
                          "With user interface. Choose tests and see all results here. "
                          "Measures this computer and any number of helpers on the network."),
    "role.helper": ("Helfer", "Helper"),
    "role.helper_desc": ("Für jeden weiteren Rechner, der mitgemessen wird. Läuft im Hintergrund "
                         "und wird von der Zentrale gesteuert.",
                         "For every additional computer to be measured. Runs in the background "
                         "and is controlled by the control center."),
    "role.remember": ("Auswahl merken", "Remember my choice"),

    # --- Assistent
    "wiz.title": ("Einrichtung", "Setup"),
    "wiz.step": ("Schritt {n} von {total}", "Step {n} of {total}"),
    "wiz.lang_title": ("Sprache", "Language"),
    "wiz.lang_text": ("In welcher Sprache möchtest du TokenMultiMeter bedienen? Umstellen geht jederzeit oben rechts.",
                      "Which language do you want to use? You can switch any time at the top right."),
    "wiz.price_title": ("Strompreis", "Electricity price"),
    "wiz.price_text": ("Damit TokenMultiMeter die Kosten pro Token berechnen kann, brauche ich deinen Strompreis. "
                       "Er steht auf deiner Stromrechnung, zum Beispiel 0,35 pro kWh.",
                       "To calculate the cost per token, TokenMultiMeter needs your electricity price. "
                       "You find it on your power bill, e.g. 0.35 per kWh."),
    "wiz.price_label": ("Preis pro kWh", "Price per kWh"),
    "wiz.currency": ("Währung", "Currency"),
    "wiz.cloud_title": ("Vergleich mit der Cloud (optional)", "Cloud comparison (optional)"),
    "wiz.cloud_text": ("Was kostet dich 1 Million Token bei einem Cloud-Anbieter? Dann zeigt TokenMultiMeter, "
                       "ob sich lokal lohnt. Kann leer bleiben.",
                       "What does 1 million tokens cost you at a cloud provider? TokenMultiMeter then shows "
                       "whether running locally pays off. May be left empty."),
    "wiz.cloud_label": ("Preis pro 1 Mio. Token", "Price per 1M tokens"),
    "wiz.back": ("Zurück", "Back"), "wiz.next": ("Weiter", "Next"), "wiz.finish": ("Fertig", "Finish"),
    "wiz.invalid": ("Bitte eine Zahl eingeben, z. B. 0,35", "Please enter a number, e.g. 0.35"),

    # --- Kopfzeile
    "hdr.help": ("Anleitung", "Manual"), "hdr.tutorial": ("Tour", "Tour"),
    "hdr.settings": ("Einstellungen", "Settings"),

    # --- Bereiche
    "sec.testplan": ("TESTPLAN", "TEST PLAN"), "sec.devices": ("RECHNER", "COMPUTERS"),
    "sec.settings": ("EINSTELLUNGEN", "SETTINGS"), "sec.costs": ("KOSTEN", "COSTS"),

    # --- Testschritte
    "step.speicher": ("Speicher prüfen", "Check memory"), "step.laden": ("Ladezeit", "Load time"),
    "step.kurz": ("Kurze Frage", "Short question"), "step.lang": ("Langer Text", "Long text"),
    "step.strom": ("Strom: 3 Zustände", "Power: 3 states"), "step.dauerlast": ("Dauerlast", "Sustained load"),
    "step.eigene": ("Eigene Frage", "Custom question"),
    "st.waiting": ("wartet", "waiting"), "st.running": ("läuft", "running"), "st.done": ("fertig", "done"),
    "st.error": ("Fehler", "error"), "st.off": ("aus", "off"), "st.skipped": ("übersprungen", "skipped"),
    "st.warning": ("Warnung", "warning"), "st.stable": ("stabil", "stable"),

    # --- Rechner
    "dev.this": ("Dieser Rechner", "This computer"), "dev.helper": ("Helfer", "Helper"),
    "dev.code_missing": ("Code fehlt", "code missing"), "dev.ollama_missing": ("Ollama fehlt", "Ollama missing"),
    "dev.add_ip": ("+ Helfer per IP hinzufügen", "+ Add helper by IP"),
    "dev.searching": ("Suche Helfer im Netz …", "Searching for helpers …"),

    # --- Einstellungen
    "set.model": ("Modell", "Model"), "set.pull": ("Modell holen", "Get model"),
    "set.repeats": ("Wiederholungen", "Repetitions"), "set.sustained": ("Dauerlast-Läufe", "Sustained runs"),
    "set.cooldown": ("Abkühlen zwischen Tests", "Cool down between tests"),

    # --- Kosten
    "cost.price": ("Strom pro kWh", "Power per kWh"), "cost.currency": ("Währung", "Currency"),
    "cost.cloud": ("Cloud pro 1 Mio. Token", "Cloud per 1M tokens"),
    "cost.device_title": ("Kosten für {name}", "Costs for {name}"),
    "cost.device_text": ("Optional. Damit rechnet TokenMultiMeter auch die Anschaffung in die Kosten pro Token ein.",
                         "Optional. TokenMultiMeter then includes the purchase price in the cost per token."),
    "cost.purchase": ("Kaufpreis", "Purchase price"), "cost.years": ("Nutzungsdauer (Jahre)", "Service life (years)"),
    "cost.hours": ("Nutzung pro Tag (Stunden)", "Use per day (hours)"),
    "cost.only_power": ("nur Strom", "power only"),

    # --- Knöpfe
    "btn.start": ("Test starten", "Start test"), "btn.stop": ("Test stoppen", "Stop test"),
    "btn.report": ("Bericht", "Report"), "btn.csv": ("CSV", "CSV"), "btn.folder": ("Ordner", "Folder"),

    # --- Live-Werte
    "kpi.tps": ("Antwort", "Answer"), "kpi.power": ("Strom", "Power"), "kpi.temp": ("Temperatur", "Temperature"),
    "kpi.clock": ("Takt", "Clock"), "kpi.cost": ("Kosten", "Cost"), "kpi.per_mtok": ("pro 1 Mio. Token", "per 1M tokens"),

    "chart.title": ("Live-Verlauf", "Live chart"),
    "chart.empty": ("Noch keine Messung. Links auf „Test starten“ klicken.", "No measurement yet. Click “Start test” on the left."),
    "timing.title": ("Letzte Antwort", "Last answer"),
    "timing.empty": ("Erscheint nach der ersten Antwort", "Appears after the first answer"),
    "timing.load": ("Modell laden", "Load model"), "timing.prompt": ("Text einlesen", "Read prompt"),
    "timing.eval": ("Antwort schreiben", "Write answer"), "timing.total": ("Gesamt", "Total"),
    "compare.title": ("Vergleich", "Comparison"), "compare.metric": ("Messung", "Metric"),
    "compare.empty": ("Ergebnisse erscheinen hier während der Messung", "Results appear here during the measurement"),
    "log.title": ("Protokoll", "Log"),

    # --- Statuszeile
    "status.ready": ("Bereit", "Ready"), "status.checking": ("Prüfe Rechner …", "Checking computers …"),
    "status.stopping": ("Wird nach dem aktuellen Schritt gestoppt …", "Stopping after the current step …"),
    "status.running": ("Läuft seit {time} · Schritt {n} von {total}", "Running for {time} · step {n} of {total}"),
    "status.done": ("Fertig · Bericht gespeichert", "Done · report saved"),

    "fair.ok": ("Vergleich fair", "Fair comparison"), "fair.warn": ("Hinweise zur Fairness", "Fairness notes"),
    "fair.error": ("So nicht vergleichbar", "Not comparable like this"),

    # --- Dialoge
    "dlg.code_title": ("Code eingeben", "Enter code"),
    "dlg.code_text": ("Code von „{name}“ eingeben. Er steht im Fenster des Helfers.",
                      "Enter the code of “{name}”. It is shown in the helper window."),
    "dlg.ip_title": ("Helfer hinzufügen", "Add helper"),
    "dlg.ip_text": ("IP-Adresse des Helfers, z. B. 192.168.1.23. Sie steht im Fenster des Helfers.",
                    "IP address of the helper, e.g. 192.168.1.23. It is shown in the helper window."),
    "dlg.rename": ("Name für diesen Rechner (erscheint im Bericht):", "Name for this computer (shown in the report):"),
    "dlg.question_title": ("Eigene Frage", "Custom question"),
    "dlg.question_text": ("Deine Testfrage. Sie wird auf allen Rechnern gleich gestellt.",
                          "Your test question. It is asked identically on all computers."),
    "dlg.no_device": ("Bitte mindestens einen Rechner auswählen.", "Please select at least one computer."),
    "dlg.no_step": ("Bitte mindestens einen Test einschalten.", "Please enable at least one test."),
    "dlg.fair_title": ("Fairness-Prüfung", "Fairness check"),
    "dlg.start_anyway": ("Trotzdem starten?", "Start anyway?"),
    "dlg.mac_pw_title": ("Strommessung am Mac", "Power measurement on Mac"),
    "dlg.mac_pw_text": ("Für die Strommessung braucht macOS einmal dein Admin-Passwort. Es wird nicht "
                        "gespeichert. Leer lassen = ohne Strommessung.",
                        "macOS needs your admin password once to measure power. It is not stored. "
                        "Leave empty = no power measurement."),
    "dlg.pull_title": ("Modell holen", "Get model"),
    "dlg.pull_text": ("{model} auf {devices} herunterladen? Das kann einige GB groß sein.",
                      "Download {model} to {devices}? This can be several GB."),
    "dlg.model_present": ("{model} ist auf allen gewählten Rechnern vorhanden.", "{model} is present on all selected computers."),
    "dlg.no_report": ("Noch keine Messung abgeschlossen.", "No measurement finished yet."),
    "dlg.busy": ("Während eines Tests nicht möglich.", "Not possible while a test is running."),
    "dlg.helper_error": ("Helfer", "Helper"),

    # --- Protokoll
    "log.helper_found": ("Helfer gefunden: {name} ({ip})", "Helper found: {name} ({ip})"),
    "log.connected": ("Verbunden mit {name}", "Connected to {name}"),
    "log.report_saved": ("Bericht gespeichert: {path}", "Report saved: {path}"),
    "log.report_failed": ("Bericht konnte nicht geschrieben werden: {err}", "Could not write report: {err}"),
    "log.done_ok": ("Messung fertig", "Measurement finished"),
    "log.done_abort": ("Messung abgebrochen", "Measurement aborted"),
    "log.done_err": ("Messung mit Fehler beendet", "Measurement ended with an error"),
    "log.pull_start": ("Lade {model} auf {name} …", "Downloading {model} to {name} …"),
    "log.pull_done": ("{model} auf {name} fertig", "{model} on {name} done"),
    "log.pull_fail": ("Download fehlgeschlagen: {err}", "Download failed: {err}"),
    "log.already": ("{name}: läuft bereits", "{name}: already running"),
    "log.conn_lost": ("Verbindung unterbrochen, versuche weiter … ({err})", "Connection lost, retrying … ({err})"),
    "log.conn_back": ("Verbindung wieder da", "Connection restored"),
    "log.conn_gave_up": ("Helfer {s} s lang nicht erreichbar, Messung abgebrochen", "Helper unreachable for {s} s, measurement aborted"),
    "log.helper_restarted": ("Helfer wurde neu gestartet, dieser Lauf ist verloren", "Helper was restarted, this run is lost"),
    "dlg.ip_invalid": ("Das ist keine gültige IP-Adresse. Sie sieht z. B. so aus: 192.168.2.119. Den 4-stelligen Code gibst du erst danach ein.",
                       "That is not a valid IP address. It looks like 192.168.2.119. You enter the 4-digit code afterwards."),
    "dev.refresh": ("Neu suchen", "Search again"),
    "log.searching": ("Suche nach Helfern im Netz …", "Searching for helpers on the network …"),
    "log.search_none": ("Keine neuen Helfer gefunden. Läuft TokenMultiMeter dort als Helfer? Sonst „+ Helfer per IP“.",
                        "No new helpers found. Is TokenMultiMeter running as helper there? Otherwise “+ Add helper by IP”."),
    "dev.remove": ("Aus der Liste entfernen", "Remove from list"),
    "err.wrong_code": ("Falscher Code", "Wrong code"),
    "err.unreachable": ("Helfer nicht erreichbar: {err}", "Helper not reachable: {err}"),

    # --- Ablauf (Runner)
    "r.sensor": ("Messung über {name}: {what}", "Measuring via {name}: {what}"),
    "r.no_sensor": ("Strom und Temperatur sind auf diesem Rechner nicht messbar", "Power and temperature cannot be measured on this computer"),
    "r.unloaded": ("Speicher frei gemacht, entladen: {models}", "Freed memory, unloaded: {models}"),
    "r.cooldown": ("Abkühlen {s} s", "Cooling down {s} s"),
    "r.loaded": ("Modell geladen: {s} s", "Model loaded: {s} s"),
    "r.gen": ("{label}: {tps} tok/s · Einlesen {pps} tok/s · {total} s", "{label}: {tps} tok/s · reading {pps} tok/s · {total} s"),
    "r.short": ("Kurze Frage {n}", "Short question {n}"), "r.long": ("Langer Text", "Long text"),
    "r.answer": ("Antwort", "Answer"), "r.run": ("Lauf {n}", "Run {n}"), "r.custom": ("Eigene Frage", "Custom question"),
    "r.p_none": ("Strom: kein Modell geladen ({s} s)", "Power: no model loaded ({s} s)"),
    "r.p_idle": ("Strom: Modell geladen, wartet ({s} s)", "Power: model loaded, idle ({s} s)"),
    "r.p_answer": ("Strom: Modell antwortet", "Power: model answering"),
    "r.no_custom": ("Keine eigene Frage eingetragen, übersprungen", "No custom question entered, skipped"),
    "r.model_missing": ("Modell {model} ist nicht installiert", "Model {model} is not installed"),
    "r.swap": ("Swap belegt: {gb} GB (Ergebnis kann langsamer sein)", "Swap in use: {gb} GB (results may be slower)"),
    "r.low_mem": ("Wenig freier Speicher für das Modell", "Little free memory for the model"),
    "r.busy": ("Rechner ist beschäftigt (Last {load})", "Computer is busy (load {load})"),
    "r.unexpected": ("Unerwarteter Fehler: {err}", "Unexpected error: {err}"),
    "r.wrong_password": ("Falsches Passwort, Strommessung aus", "Wrong password, power measurement off"),

    # --- Phasen
    "ph.none": ("kein Modell", "no model"), "ph.idle": ("geladen, wartet", "loaded, idle"),
    "ph.answer": ("antwortet", "answering"), "ph.load": ("laden", "loading"), "ph.short": ("kurze Frage", "short question"),
    "ph.long": ("langer Text", "long text"), "ph.cool": ("abkühlen", "cooling"), "ph.custom": ("eigene Frage", "custom question"),
    "ph.sustained": ("Dauerlast {n}", "sustained {n}"),

    # --- Kennzahlen
    "m.load_s": ("Ladezeit", "Load time"), "m.short_tps": ("Antwort (kurze Frage)", "Answer (short question)"),
    "m.prefill_tps": ("Text einlesen", "Prompt reading"), "m.drop_pct": ("Drosselung Dauerlast", "Throttling (sustained)"),
    "m.answer_w": ("Strom beim Antworten", "Power while answering"), "m.tok_per_w": ("Token pro Watt", "Tokens per watt"),
    "m.max_temp": ("Höchste Temperatur", "Max. temperature"),
    "m.kwh_mtok": ("Strom pro 1 Mio. Token", "Energy per 1M tokens"),
    "m.cost_mtok": ("Kosten pro 1 Mio. Token", "Cost per 1M tokens"),

    # --- Fairness
    "f.no_ollama": ("{name}: Ollama läuft nicht", "{name}: Ollama is not running"),
    "f.model_missing": ("{name}: Modell {model} fehlt (Knopf „Modell holen“)", "{name}: model {model} missing (button “Get model”)"),
    "f.swap": ("{name}: {gb} GB Swap belegt, vorher Programme schließen", "{name}: {gb} GB swap in use, close programs first"),
    "f.busy": ("{name}: Rechner ist beschäftigt", "{name}: computer is busy"),
    "f.no_sensor": ("{name}: Strom und Temperatur nicht messbar, nur Tempo", "{name}: power and temperature not measurable, speed only"),
    "f.not_identical": ("Das Modell ist auf den Rechnern nicht identisch (andere Datei/Version)", "The model is not identical on all computers (different file/version)"),
    "f.versions": ("Unterschiedliche Ollama-Versionen: {v}", "Different Ollama versions: {v}"),
    "f.tm_versions": ("Veraltete TokenMultiMeter-Version auf: {names}. Bitte überall Version {v} verwenden.",
                      "Outdated TokenMultiMeter version on: {names}. Please use version {v} everywhere."),
    "f.ok": ("Vergleich ist fair: gleiches Modell, gleiche Einstellungen", "Comparison is fair: same model, same settings"),

    # --- Bericht
    "rep.title": ("TokenMultiMeter Bericht", "TokenMultiMeter report"),
    "rep.sub": ("Modell {model} · Kontext {ctx} · {date}", "Model {model} · context {ctx} · {date}"),
    "rep.devices": ("Geräte", "Devices"), "rep.fairness": ("Fairness-Prüfung", "Fairness check"),
    "rep.results": ("Ergebnisse", "Results"), "rep.power3": ("Strom in drei Zuständen", "Power in three states"),
    "rep.state": ("Zustand", "State"), "rep.history": ("Verlauf", "History"),
    "rep.c_tps": ("Antworttempo live", "Live answer speed"), "rep.c_power": ("Strom", "Power"),
    "rep.c_temp": ("Temperatur Grafik", "GPU temperature"), "rep.c_clock": ("Takt Grafik", "GPU clock"),
    "rep.c_sustained": ("Dauerlast: Tempo je Lauf (tok/s)", "Sustained load: speed per run (tok/s)"),
    "rep.run": ("Lauf {n}", "Run {n}"), "rep.time": ("Zeit (s)", "Time (s)"),
    "rep.not_measurable": ("{what}: auf diesen Geräten nicht messbar", "{what}: not measurable on these devices"),
    "rep.measured_by": ("Messung", "Measured via"),
    "rep.costs": ("Kosten pro 1 Mio. Token", "Cost per 1M tokens"),
    "rep.cost_power": ("Strom", "Electricity"), "rep.cost_hw": ("Hardware", "Hardware"),
    "rep.cost_total": ("Summe", "Total"), "rep.cost_cloud": ("Cloud (dein Preis)", "Cloud (your price)"),
    "rep.cost_energy": ("Energie", "Energy"),
    "rep.cost_note": ("Strompreis {price} {cur}/kWh. Strom laut Sensor (Grafik/Chip), der ganze Rechner braucht mehr.",
                      "Electricity price {price} {cur}/kWh. Power from sensor (GPU/chip); the whole computer uses more."),
    "rep.better": ("Besser bei", "Better at"), "rep.too_little": ("Zu wenig Daten für einen Vergleich.", "Not enough data for a comparison."),
    "rep.single": ("{name} antwortet mit {tps}", "{name} answers at {tps}"),
    "rep.single_w": ("und braucht dabei etwa {w}", "using about {w}"),
    "rep.single_drop": ("Unter Dauerlast: {d}.", "Under sustained load: {d}."),
    "rep.foot": ("Erstellt mit TokenMultiMeter {v}. Der Bericht enthält keine Rechner- oder Benutzernamen. "
                 "Strom = Grafik/Chip laut Sensor, nicht an der Steckdose gemessen.",
                 "Created with TokenMultiMeter {v}. The report contains no host or user names. "
                 "Power = GPU/chip from sensor, not measured at the wall socket."),
    "rep.card_sub": ("{model} · lokal mit Ollama", "{model} · local with Ollama"),
    "rep.card_foot": ("Gemessen mit TokenMultiMeter · Strom laut Sensor", "Measured with TokenMultiMeter · power from sensor"),
    "rep.ranking": ("Rangliste", "Ranking"), "rep.compare": ("Vergleich", "Comparison"),

    "hw.each": ("je", "each"), "hw.unified": ("gemeinsamer Speicher", "unified memory"),
    # --- Helferfenster
    "hw.title": ("TokenMultiMeter Helfer", "TokenMultiMeter helper"),
    "hw.device": ("Gerät", "Device"), "hw.code": ("Code", "Code"), "hw.ip": ("IP-Adresse", "IP address"),
    "hw.code_hint": ("Diesen Code in der Zentrale eingeben", "Enter this code in the control center"),
    "hw.ready": ("Bereit · wartet auf die Zentrale", "Ready · waiting for the control center"),
    "hw.running": ("Test läuft · Fenster offen lassen", "Test running · keep this window open"),
    "hw.finished": ("Test beendet · bereit für den nächsten", "Test finished · ready for the next one"),
    "hw.mac_pw": ("Admin-Passwort für Strommessung", "Admin password for power measurement"),
    "hw.mac_btn": ("Übernehmen", "Apply"), "hw.mac_ok": ("Strommessung aktiv", "Power measurement active"),
    "hw.info": ("Die Zentrale findet diesen Helfer automatisch im Heimnetz. Erscheint er nicht, dort "
                "„+ Helfer per IP hinzufügen“ wählen.",
                "The control center finds this helper automatically on the home network. If it does not "
                "appear, choose “+ Add helper by IP” there."),
    "hw.port_busy": ("Port {port} ist belegt. Läuft der Helfer schon?", "Port {port} is in use. Is the helper already running?"),
}

TIPS = {
    "step.speicher": ("Prüft vor dem Start, ob das Modell installiert ist, genug Speicher frei ist und kein Swap "
                      "benutzt wird. Swap macht jede Messung langsamer und damit unfair.",
                      "Checks before the start that the model is installed, enough memory is free and no swap "
                      "is used. Swap slows every measurement down and makes it unfair."),
    "step.laden": ("Entlädt alle Modelle und lädt das gewählte Modell neu. Gemessen wird der Kaltstart von der "
                   "Festplatte in den Grafikspeicher.",
                   "Unloads all models and loads the selected one again. Measures the cold start from disk "
                   "into GPU memory."),
    "step.kurz": ("Eine kurze Frage, mehrmals hintereinander. Zeigt das reine Antworttempo in Token pro Sekunde.",
                  "A short question, asked several times. Shows the pure answer speed in tokens per second."),
    "step.lang": ("Ein langer Text (ca. 3.000 Wörter) wird eingelesen. Misst das Einlesetempo (Prefill), wichtig "
                  "für RAG. Jeder Lauf hat einen neuen Anfang, damit nichts aus dem Zwischenspeicher kommt.",
                  "A long text (about 3,000 words) is read in. Measures prompt reading speed (prefill), important "
                  "for RAG. Every run has a new beginning so nothing comes from the cache."),
    "step.strom": ("Misst den Strom in drei Zuständen: kein Modell geladen, Modell geladen und wartet, Modell antwortet.",
                   "Measures power in three states: no model loaded, model loaded and idle, model answering."),
    "step.dauerlast": ("Mehrere lange Antworten ohne Pause. Zeigt, ob der Rechner warm und langsamer wird (Drosselung).",
                       "Several long answers without a break. Shows whether the computer heats up and slows down (throttling)."),
    "step.eigene": ("Deine eigene Frage. Beim Einschalten fragt TokenMultiMeter nach dem Text.",
                    "Your own question. TokenMultiMeter asks for the text when you switch it on."),
    "kpi.tps": ("Antworttempo in Token pro Sekunde, live. Ein Token ist ungefähr ein dreiviertel Wort.",
                "Answer speed in tokens per second, live. One token is roughly three quarters of a word."),
    "kpi.power": ("Aktueller Strom laut Sensor (Grafikkarte bzw. Chip), nicht an der Steckdose.",
                  "Current power from the sensor (GPU or chip), not at the wall socket."),
    "kpi.temp": ("Höchste Temperatur der Grafikkarte(n). Ab etwa 85 °C senken viele Karten ihren Takt.",
                 "Highest GPU temperature. From about 85 °C many cards lower their clock."),
    "kpi.clock": ("Takt der Grafik in MHz. Fällt er unter Last, drosselt der Rechner.",
                  "GPU clock in MHz. If it drops under load, the computer is throttling."),
    "kpi.cost": ("Was 1 Million Token mit diesem Rechner kosten, berechnet aus Strom, Tempo und deinem Strompreis. "
                 "Mit Kaufpreis (⚙ am Rechner) inklusive Hardware.",
                 "What 1 million tokens cost on this computer, from power, speed and your electricity price. "
                 "Including hardware if a purchase price is set (⚙ at the computer)."),
    "chart": ("Verlauf über die ganze Messung. Oben umschalten zwischen Tempo, Strom, Temperatur und Takt. "
              "Jede Farbe ist ein Rechner.",
              "History of the whole measurement. Switch between speed, power, temperature and clock at the top. "
              "Each color is one computer."),
    "timing": ("Wie lange die letzte Antwort gedauert hat, aufgeteilt in Laden, Einlesen und Schreiben.",
               "How long the last answer took, split into loading, reading and writing."),
    "compare": ("Die wichtigsten Ergebnisse nebeneinander. Grün ist der jeweils bessere Rechner.",
                "The key results side by side. Green marks the better computer."),
    "log": ("Alles, was gerade passiert, mit Uhrzeit. Warnungen gelb, Fehler rot.",
            "Everything that is happening, with time. Warnings in yellow, errors in red."),
    "devices": ("Alle Rechner, die gemessen werden. Helfer im Heimnetz erscheinen automatisch. Haken setzen und "
                "einmal den Code eingeben. Doppelklick auf den Namen zum Umbenennen, ⚙ für Kaufpreis.",
                "All computers being measured. Helpers on the home network appear automatically. Tick the box and "
                "enter the code once. Double-click the name to rename, ⚙ for purchase price."),
    "refresh": ("Sucht erneut nach Helfern im Heimnetz. Auch entfernte Helfer erscheinen wieder, wenn sie laufen.",
                "Searches the home network for helpers again. Removed helpers reappear too if they are running."),
    "add_ip": ("Falls ein Helfer nicht automatisch erscheint, hier mit seiner IP-Adresse hinzufügen.",
               "If a helper does not appear automatically, add it here with its IP address."),
    "model": ("Das Modell, das auf allen Rechnern getestet wird. Es muss überall exakt gleich sein.",
              "The model tested on all computers. It must be exactly the same everywhere."),
    "pull": ("Lädt das Modell auf alle Rechner, auf denen es fehlt.", "Downloads the model to all computers where it is missing."),
    "repeats": ("Wie oft die kurze Frage gestellt wird. Mehr ergibt einen genaueren Mittelwert.",
                "How often the short question is asked. More gives a more accurate average."),
    "sustained": ("Wie viele lange Antworten bei der Dauerlast hintereinander laufen.",
                  "How many long answers run back to back in the sustained test."),
    "cooldown": ("Wartet zwischen den Tests 30 Sekunden, damit jeder Test ähnlich warm beginnt.",
                 "Waits 30 seconds between tests so each test starts at a similar temperature."),
    "price": ("Dein Strompreis pro kWh, steht auf der Stromrechnung.", "Your electricity price per kWh, see your power bill."),
    "cloud": ("Optional: Preis pro 1 Mio. Token eines Cloud-Anbieters für den Vergleich.",
              "Optional: price per 1M tokens at a cloud provider for comparison."),
    "start": ("Startet alle angehakten Tests auf allen gewählten Rechnern gleichzeitig. Vorher wird die Fairness geprüft.",
              "Starts all ticked tests on all selected computers at once. Fairness is checked first."),
    "report": ("Öffnet den Bericht im Browser. Über Drucken als PDF speichern.", "Opens the report in the browser. Save as PDF via print."),
    "csv": ("Öffnet die Rohdaten (jede Sekunde ein Messpunkt).", "Opens the raw data (one data point per second)."),
    "folder": ("Öffnet den Ordner dieser Messung mit Bericht, Ergebnisbild und Rohdaten.",
               "Opens the folder of this measurement with report, result image and raw data."),
    "fair": ("Ergebnis der Fairness-Prüfung. Klick für Details.", "Result of the fairness check. Click for details."),
    "help": ("Bedienungsanleitung öffnen (F1)", "Open the manual (F1)"),
    "tour": ("Kurze Tour durch die Oberfläche", "Short tour of the interface"),
    "lang": ("Sprache umschalten", "Switch language"),
    "info": ("Mehr dazu in der Anleitung", "More in the manual"),
    "gear": ("Kaufpreis und Nutzung für die Kostenrechnung", "Purchase price and usage for the cost calculation"),
    "rename": ("Doppelklick zum Umbenennen. Der Name erscheint im Bericht.", "Double-click to rename. The name appears in the report."),
}

TUTORIAL = [
    ("header", ("Willkommen bei TokenMultiMeter", "Welcome to TokenMultiMeter"),
     ("TokenMultiMeter misst, wie schnell und sparsam lokale KI-Modelle auf deinen Rechnern laufen und was 1 Million "
      "Token kostet. Die Tour dauert eine Minute.",
      "TokenMultiMeter measures how fast and efficiently local AI models run on your computers and what 1 million "
      "tokens cost. The tour takes one minute.")),
    ("devices", ("1 · Rechner wählen", "1 · Choose computers"),
     ("Dieser Rechner ist dabei. Für weitere Rechner TokenMultiMeter dort als „Helfer“ starten, sie erscheinen hier "
      "automatisch. Mit ⚙ trägst du den Kaufpreis für die Kostenrechnung ein.",
      "This computer is included. For more computers, start TokenMultiMeter there as “Helper”; they appear here "
      "automatically. Use ⚙ to enter the purchase price for the cost calculation.")),
    ("settings", ("2 · Modell und Kosten", "2 · Model and costs"),
     ("Wähle das Modell, das überall getestet wird. Darunter stehen Strompreis und Cloud-Vergleich.",
      "Choose the model tested everywhere. Below are electricity price and cloud comparison.")),
    ("steps", ("3 · Testplan", "3 · Test plan"),
     ("Klicke auf einen Test, um ihn ein- oder auszuschalten. Fahr mit der Maus darüber für eine Erklärung.",
      "Click a test to switch it on or off. Hover over it for an explanation.")),
    ("start", ("4 · Starten", "4 · Start"),
     ("TokenMultiMeter prüft zuerst, ob der Vergleich fair ist, dann laufen alle Tests auf allen Rechnern gleichzeitig.",
      "TokenMultiMeter first checks that the comparison is fair, then all tests run on all computers at once.")),
    ("kpis", ("5 · Live-Werte", "5 · Live values"),
     ("Tempo, Strom, Temperatur, Takt und die Kosten pro 1 Mio. Token, jede Sekunde neu.",
      "Speed, power, temperature, clock and cost per 1M tokens, updated every second.")),
    ("chart", ("6 · Verlauf", "6 · History"),
     ("Hier siehst du zum Beispiel, ob ein Rechner unter Dauerlast drosselt.",
      "Here you can see, for example, whether a computer throttles under sustained load.")),
    ("compare", ("7 · Vergleich", "7 · Comparison"),
     ("Die Ergebnisse nebeneinander, der bessere Wert ist grün.", "Results side by side, the better value is green.")),
    ("log", ("8 · Bericht", "8 · Report"),
     ("Am Ende entstehen automatisch Bericht, Ergebnisbild und Rohdaten, ohne Rechner- oder Benutzernamen.",
      "At the end TokenMultiMeter creates a report, a result image and raw data, without host or user names.")),
    ("help", ("9 · Hilfe", "9 · Help"),
     ("Die komplette Anleitung findest du hier oder mit F1. Die ⓘ-Zeichen springen direkt zum passenden Kapitel. "
      "Die Tour startest du jederzeit wieder über „Tour“.",
      "The full manual is here or via F1. The ⓘ icons jump straight to the matching chapter. Start this tour "
      "again any time via “Tour”.")),
]


def tip(key):
    pair = TIPS[key]
    return pair[1] if _lang == "en" else pair[0]


def tutorial():
    i = 1 if _lang == "en" else 0
    return [(a, ti[i], tx[i]) for a, ti, tx in TUTORIAL]
