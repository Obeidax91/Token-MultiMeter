"""Eingebaute Bedienungsanleitung / built-in manual.

Format je Kapitel: (id, (Titel de, Titel en), (Text de, Text en))
Im Text: "## " Zwischenüberschrift, "• " Aufzählung, "$ " Befehl/Code, "! " Hinweis.
"""

CHAPTERS = [
    ("overview", ("Überblick", "Overview"), (
"""TokenMultiMeter misst fair und wiederholbar, wie schnell und sparsam lokale Sprachmodelle (über Ollama) auf deinen Rechnern laufen und was 1 Million Token kostet.

## Was TokenMultiMeter misst
• Ladezeit: wie lange das Modell zum Laden braucht (Kaltstart)
• Antworttempo: Token pro Sekunde beim Schreiben
• Einlesetempo: wie schnell langer Text gelesen wird (wichtig für RAG)
• Strom in drei Zuständen: kein Modell, Modell wartet, Modell antwortet
• Dauerlast: ob der Rechner warm und langsamer wird
• Kosten pro 1 Million Token: aus Strom, Tempo, Strompreis und optional dem Kaufpreis

## Was du bekommst
• Live-Werte und Kurven während der Messung
• Einen Bericht als Webseite (als PDF druckbar)
• Ein Ergebnisbild zum Teilen
• Rohdaten als CSV und JSON

! Berichte enthalten keine Rechner- oder Benutzernamen. Sie sind zum Teilen gedacht.""",
"""TokenMultiMeter measures fairly and repeatably how fast and efficiently local language models (via Ollama) run on your computers and what 1 million tokens cost.

## What TokenMultiMeter measures
• Load time: how long the model takes to load (cold start)
• Answer speed: tokens per second while writing
• Prompt reading speed: how fast long text is read (important for RAG)
• Power in three states: no model, model idle, model answering
• Sustained load: whether the computer heats up and slows down
• Cost per 1 million tokens: from power, speed, electricity price and optionally the purchase price

## What you get
• Live values and charts during the measurement
• A report as a web page (printable as PDF)
• A result image to share
• Raw data as CSV and JSON

! Reports contain no host or user names. They are meant to be shared.""")),

    ("quickstart", ("Schnellstart", "Quick start"), (
"""## 1. Voraussetzung
• Ollama ist installiert und läuft (ollama.com).
• Das gewünschte Modell ist geladen, z. B.:
$ ollama pull qwen3:14b

## 2. TokenMultiMeter starten
• TokenMultiMeter öffnen und „Zentrale“ wählen.
• Beim ersten Start fragt ein Assistent nach Sprache und Strompreis.

## 3. Messen
• Links das Modell wählen.
• Im Testplan die gewünschten Tests anklicken (ein/aus).
• „Test starten“ klicken. TokenMultiMeter prüft zuerst die Fairness.

## 4. Ergebnis
• Am Ende öffnet „Bericht“ die Auswertung im Browser.
• „Ordner“ zeigt alle Dateien der Messung.

! Ein vollständiger Durchlauf dauert je nach Rechner 10 bis 20 Minuten. Für einen schnellen Probelauf Wiederholungen auf 1 und Dauerlast-Läufe auf 2 stellen.""",
"""## 1. Requirements
• Ollama is installed and running (ollama.com).
• The model you want is downloaded, e.g.:
$ ollama pull qwen3:14b

## 2. Start TokenMultiMeter
• Open TokenMultiMeter and choose “Control center”.
• On first start a wizard asks for language and electricity price.

## 3. Measure
• Choose the model on the left.
• Click the tests you want in the test plan (on/off).
• Click “Start test”. TokenMultiMeter checks fairness first.

## 4. Result
• At the end, “Report” opens the evaluation in your browser.
• “Folder” shows all files of the measurement.

! A full run takes 10 to 20 minutes depending on the computer. For a quick trial set repetitions to 1 and sustained runs to 2.""")),

    ("multi", ("Mehrere Rechner", "Multiple computers"), (
"""TokenMultiMeter kann beliebig viele Rechner gleichzeitig messen: Laptops, PCs, Macs, gemischt.

## So geht's
• Auf jedem weiteren Rechner TokenMultiMeter öffnen und „Helfer“ wählen.
• Der Helfer zeigt Gerätename, einen 4-stelligen Code und seine IP-Adresse.
• In der Zentrale erscheint er nach wenigen Sekunden unter „Rechner“.
• Haken setzen und einmal den Code eingeben.
• „Test starten“ startet alle Rechner gleichzeitig.
• ✕ neben einem Helfer entfernt ihn aus der Liste. Zurück holst du ihn mit „⟳ Neu suchen“ oder „+ Helfer per IP hinzufügen“.
• Alle Rechner brauchen dieselbe TokenMultiMeter-Version (steht in der Titelleiste). Sonst warnt die Fairness-Prüfung.

## Helfer erscheint nicht?
• „⟳ Neu suchen“ klicken.
• Beide Rechner müssen im selben Heimnetz sein.
• In der Zentrale „+ Helfer per IP hinzufügen“ wählen und die IP vom Helfer eintragen.
• Firewall: TokenMultiMeter beim ersten Start ins Netz lassen (nur privates Netz).
• Benötigte Ports: 8765 (TCP) und 8766 (UDP).

## Tipps für saubere Messungen
• Am genauesten misst du, wenn die Zentrale auf einem dritten Rechner läuft. Dann den Haken bei „Dieser Rechner“ entfernen.
• Den Helfer-Rechner während der Messung nicht benutzen.
• Laptops am Netzteil betreiben.

## Ohne Oberfläche (Server, SSH)
$ TokenMultiMeter --helfer
$ TokenMultiMeter --cli --model qwen3:14b""",
"""TokenMultiMeter can measure any number of computers at the same time: laptops, PCs, Macs, mixed.

## How it works
• Open TokenMultiMeter on every additional computer and choose “Helper”.
• The helper shows the device name, a 4-digit code and its IP address.
• After a few seconds it appears in the control center under “Computers”.
• Tick the box and enter the code once.
• “Start test” starts all computers at the same time.
• ✕ next to a helper removes it from the list. Bring it back with “⟳ Search again” or “+ Add helper by IP”.
• All computers need the same TokenMultiMeter version (shown in the title bar). Otherwise the fairness check warns.

## Helper does not appear?
• Click “⟳ Search again”.
• Both computers must be on the same home network.
• In the control center choose “+ Add helper by IP” and enter the helper's IP.
• Firewall: allow TokenMultiMeter on first start (private network only).
• Ports used: 8765 (TCP) and 8766 (UDP).

## Tips for clean measurements
• The most accurate setup runs the control center on a third computer. Then untick “This computer”.
• Do not use the helper computer during the measurement.
• Keep laptops plugged in.

## Without interface (server, SSH)
$ TokenMultiMeter --helfer
$ TokenMultiMeter --cli --model qwen3:14b""")),

    ("tests", ("Die Tests", "The tests"), (
"""## Speicher prüfen
Prüft, ob das Modell installiert ist, genug Speicher frei ist und kein Swap benutzt wird. Swap verlangsamt alles und macht Vergleiche unfair.

## Ladezeit
Entlädt alle Modelle und lädt das gewählte neu. Zeigt den Kaltstart von der Festplatte in den Grafikspeicher.

## Kurze Frage
Eine kurze Frage, mehrmals hintereinander. Ergebnis: Antworttempo in Token pro Sekunde (Mittelwert).

## Langer Text
Ein Text mit rund 3.000 Wörtern wird eingelesen und zusammengefasst. Ergebnis: Einlesetempo (Prefill). Jeder Lauf beginnt anders, damit Ollama nichts aus dem Zwischenspeicher nimmt.

## Strom: 3 Zustände
Je 30 Sekunden ohne Modell und mit geladenem, wartendem Modell, danach eine Antwort. So siehst du Leerlauf, Bereitschaft und Volllast getrennt.

## Dauerlast
Mehrere lange Antworten ohne Pause. Fällt das Tempo von Lauf zu Lauf, drosselt der Rechner wegen Wärme.

## Eigene Frage
Deine eigene Testfrage, auf allen Rechnern gleich.

## Feste Einstellungen
• Kontext 8192 Token, Temperatur 0, fester Seed 42
• Die Testfragen sind immer gleich (auf Deutsch), auch wenn die Oberfläche auf Englisch steht. So bleiben Ergebnisse untereinander vergleichbar.""",
"""## Check memory
Checks that the model is installed, enough memory is free and no swap is used. Swap slows everything down and makes comparisons unfair.

## Load time
Unloads all models and loads the selected one again. Shows the cold start from disk into GPU memory.

## Short question
A short question asked several times. Result: answer speed in tokens per second (average).

## Long text
A text of about 3,000 words is read and summarized. Result: prompt reading speed (prefill). Each run starts differently so Ollama cannot use its cache.

## Power: 3 states
30 seconds each without a model and with the model loaded and idle, then one answer. Shows idle, standby and full load separately.

## Sustained load
Several long answers without a break. If speed drops from run to run, the computer is throttling because of heat.

## Custom question
Your own test question, identical on all computers.

## Fixed settings
• Context 8192 tokens, temperature 0, fixed seed 42
• The test prompts are always the same (in German), even with the English interface. This keeps results comparable between users.""")),

    ("power", ("Strom und Sensoren", "Power and sensors"), (
"""TokenMultiMeter liest Strom, Temperatur und Takt jede Sekunde vom Sensor des Rechners.

## Was wo messbar ist
• NVIDIA-Grafikkarten (Linux, Windows): Strom, Temperatur, Takt, Auslastung je Karte über nvidia-smi
• Apple Silicon (M1 bis M4): Strom von Chip und Grafik, Wärmestufe über powermetrics
• AMD unter Linux: Strom und Temperatur, soweit der Treiber es anbietet
• Andere Rechner: nur Tempo. Strom steht dann auf „nicht messbar“ statt falscher Zahlen.

## Mac: Admin-Passwort
macOS erlaubt die Strommessung nur mit Admin-Rechten. TokenMultiMeter fragt einmal pro Sitzung nach dem Passwort. Es wird nicht gespeichert und nur an das Mac-Programm powermetrics weitergegeben.

! Gemessen wird der Sensor von Grafikkarte bzw. Chip, nicht der ganze Rechner an der Steckdose. Ein Desktop-PC braucht deutlich mehr als angezeigt, beim Mac ist der Unterschied klein.

## Mehrere Grafikkarten
Strom wird addiert, Temperatur ist die heißeste Karte, Takt ist der Mittelwert.""",
"""TokenMultiMeter reads power, temperature and clock from the computer's sensor every second.

## What can be measured where
• NVIDIA graphics cards (Linux, Windows): power, temperature, clock, load per card via nvidia-smi
• Apple Silicon (M1 to M4): chip and GPU power, thermal level via powermetrics
• AMD on Linux: power and temperature where the driver provides them
• Other computers: speed only. Power shows “not measurable” instead of wrong numbers.

## Mac: admin password
macOS only allows power measurement with admin rights. TokenMultiMeter asks for the password once per session. It is not stored and only passed to the macOS tool powermetrics.

! The sensor of the GPU or chip is measured, not the whole computer at the wall socket. A desktop PC uses considerably more than shown; on a Mac the difference is small.

## Several graphics cards
Power is added up, temperature is the hottest card, clock is the average.""")),

    ("costs", ("Kosten pro Token", "Cost per token"), (
"""TokenMultiMeter berechnet, was 1 Million Token auf jedem Rechner kosten.

## Stromkosten
Energie pro 1 Mio. Token = Watt beim Antworten ÷ Token pro Sekunde × 1.000.000 ÷ 3.600.000 (in kWh)
Stromkosten = Energie × dein Strompreis pro kWh

## Hardwarekosten (optional)
Mit ⚙ neben einem Rechner trägst du Kaufpreis, Nutzungsdauer und Stunden pro Tag ein.
Kosten pro Stunde = Kaufpreis ÷ (Jahre × 365 × Stunden pro Tag)
Hardware pro 1 Mio. Token = Kosten pro Stunde × Stunden für 1 Mio. Token

## Beispiel
MacBook mit 12,4 W bei 11,4 Token/s: etwa 0,30 kWh pro 1 Mio. Token. Bei 0,35 €/kWh sind das rund 0,11 €.

## Cloud-Vergleich
Trag den Preis pro 1 Mio. Token eines Cloud-Anbieters ein, dann steht er im Bericht daneben.

! Grundlage ist der Sensorwert (siehe „Strom und Sensoren“). Die echten Kosten des ganzen Rechners sind höher, besonders bei Desktop-PCs.

## Wo ändern?
Strompreis, Währung und Cloud-Preis stehen links unter „Kosten“.""",
"""TokenMultiMeter calculates what 1 million tokens cost on each computer.

## Electricity cost
Energy per 1M tokens = watts while answering ÷ tokens per second × 1,000,000 ÷ 3,600,000 (in kWh)
Electricity cost = energy × your price per kWh

## Hardware cost (optional)
Use ⚙ next to a computer to enter purchase price, service life and hours per day.
Cost per hour = purchase price ÷ (years × 365 × hours per day)
Hardware per 1M tokens = cost per hour × hours needed for 1M tokens

## Example
MacBook at 12.4 W and 11.4 tokens/s: about 0.30 kWh per 1M tokens. At 0.35 per kWh that is about 0.11.

## Cloud comparison
Enter the price per 1M tokens of a cloud provider and it appears next to your results in the report.

! The basis is the sensor value (see “Power and sensors”). The real cost of the whole computer is higher, especially for desktop PCs.

## Where to change?
Electricity price, currency and cloud price are on the left under “Costs”.""")),

    ("fairness", ("Fairness-Prüfung", "Fairness check"), (
"""Vor jedem Start prüft TokenMultiMeter, ob der Vergleich fair ist. Das Ergebnis steht oben rechts.

## Was geprüft wird
• Läuft Ollama auf jedem Rechner?
• Ist das Modell überall vorhanden und exakt gleich (gleiche Prüfsumme, nicht nur gleicher Name)?
• Gleiche Ollama-Version (Hinweis, kein Abbruch)
• Wird Swap benutzt? (Hinweis)
• Ist der Rechner gerade beschäftigt? (Hinweis)

## Farben
• Grün: alles fair
• Gelb: Hinweise, Start trotzdem möglich
• Rot: so nicht vergleichbar, zum Beispiel weil ein Modell fehlt

! Fehlt ein Modell, holt „Modell holen“ es auf alle Rechner, auf denen es fehlt.""",
"""Before every start TokenMultiMeter checks whether the comparison is fair. The result is shown at the top right.

## What is checked
• Is Ollama running on every computer?
• Is the model present everywhere and exactly identical (same checksum, not just same name)?
• Same Ollama version (note, no stop)
• Is swap in use? (note)
• Is the computer busy right now? (note)

## Colors
• Green: everything fair
• Yellow: notes, start still possible
• Red: not comparable like this, e.g. because a model is missing

! If a model is missing, “Get model” downloads it to all computers where it is missing.""")),

    ("files", ("Bericht und Dateien", "Report and files"), (
"""Nach jeder Messung legt TokenMultiMeter einen Ordner an:
$ <Benutzerordner>/TokenMultiMeter/<Datum_Uhrzeit>/

## Dateien
• bericht.html: der Bericht. Im Browser öffnen, über „Drucken → Als PDF speichern“ wird ein PDF daraus.
• ergebnis.png: Ergebniskarte zum Teilen (bei 3 oder mehr Rechnern als Rangliste)
• messpunkte.csv: jede Sekunde ein Messpunkt, öffnet direkt in Excel
• rohdaten.json: alles inklusive Geräteinfos, für eigene Auswertungen oder Animationen

## Datenschutz
• Keine Rechner- oder Benutzernamen, keine Pfade, keine IP-Adressen im Bericht
• Angezeigt wird nur der Gerätename, den du vergibst (Doppelklick auf den Namen in der Rechnerliste)
• Alles bleibt auf deinem Rechner, TokenMultiMeter sendet nichts ins Internet""",
"""After every measurement TokenMultiMeter creates a folder:
$ <home folder>/TokenMultiMeter/<date_time>/

## Files
• report.html: the report. Open it in a browser; “Print → Save as PDF” turns it into a PDF.
• result.png: result card to share (a ranking for 3 or more computers)
• data_points.csv: one data point per second, opens in Excel
• raw_data.json: everything including device info, for your own analyses or animations

## Privacy
• No host or user names, no paths, no IP addresses in the report
• Only the device name you choose is shown (double-click the name in the computer list)
• Everything stays on your computer; TokenMultiMeter sends nothing to the internet""")),

    ("trouble", ("Fehlerbehebung", "Troubleshooting"), (
"""## „Ollama läuft nicht“
• Ollama starten (Programm öffnen oder im Terminal: ollama serve).
• Prüfen im Browser: http://127.0.0.1:11434 muss „Ollama is running“ zeigen.

## „Modell fehlt“
• Links „Modell holen“ klicken oder im Terminal: ollama pull <modell>

## Helfer wird nicht gefunden
• Gleiches Netz? Firewall erlaubt? Sonst „+ Helfer per IP hinzufügen“.
• „Falscher Code“: den Code im Helferfenster genau abtippen.
• „Port belegt“: TokenMultiMeter läuft auf diesem Rechner schon als Helfer.

## Keine Stromwerte
• Mac: Admin-Passwort wurde nicht eingegeben oder war falsch.
• Windows/Linux ohne NVIDIA: nicht messbar, siehe „Strom und Sensoren“.

## Ergebnisse wirken zu langsam
• Swap-Warnung beachten: Programme schließen, Rechner neu starten.
• Laptop am Netzteil? Energiesparmodus aus?
• Bei Grafikkarten mit wenig Speicher passt das Modell nicht komplett hinein.

## Warnung beim ersten Start
• Windows: „Weitere Informationen → Trotzdem ausführen“
• macOS: Rechtsklick auf TokenMultiMeter → „Öffnen“ → „Öffnen“""",
"""## “Ollama is not running”
• Start Ollama (open the app or in a terminal: ollama serve).
• Check in a browser: http://127.0.0.1:11434 must show “Ollama is running”.

## “Model missing”
• Click “Get model” on the left or in a terminal: ollama pull <model>

## Helper is not found
• Same network? Firewall allowed? Otherwise “+ Add helper by IP”.
• “Wrong code”: type the code from the helper window exactly.
• “Port in use”: TokenMultiMeter is already running as a helper on this computer.

## No power values
• Mac: admin password not entered or wrong.
• Windows/Linux without NVIDIA: not measurable, see “Power and sensors”.

## Results seem too slow
• Watch for the swap warning: close programs, restart the computer.
• Laptop plugged in? Power saving off?
• On GPUs with little memory the model may not fit completely.

## Warning on first start
• Windows: “More info → Run anyway”
• macOS: right-click TokenMultiMeter → “Open” → “Open”""")),

    ("shortcuts", ("Tastenkürzel und Bedienung", "Shortcuts and controls"), (
"""## Tastenkürzel
• F1: diese Anleitung
• Strg/Cmd + Enter: Test starten oder stoppen

## Bedienhilfen
• Maus über ein Element halten: kurze Erklärung
• ⓘ neben einer Überschrift: springt zum passenden Kapitel dieser Anleitung
• „Tour“ oben rechts: startet die Einführung erneut
• DE/EN oben rechts: Sprache umschalten
• Doppelklick auf einen Rechnernamen: umbenennen
• ⚙ neben einem Rechner: Kaufpreis für die Kostenrechnung

## Einstellungen zurücksetzen
Die Einstellungen liegen in der Datei .tokenmultimeter.json im Benutzerordner. Löschen setzt TokenMultiMeter auf den ersten Start zurück.""",
"""## Shortcuts
• F1: this manual
• Ctrl/Cmd + Enter: start or stop the test

## Controls
• Hover over an element: short explanation
• ⓘ next to a heading: jumps to the matching chapter of this manual
• “Tour” at the top right: starts the introduction again
• DE/EN at the top right: switch language
• Double-click a computer name: rename
• ⚙ next to a computer: purchase price for the cost calculation

## Reset settings
Settings are stored in the file .tokenmultimeter.json in your home folder. Deleting it resets TokenMultiMeter to the first start.""")),
]
