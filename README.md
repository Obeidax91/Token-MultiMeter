<p align="center">
  <img src="docs/media/banner.png" alt="TokenMultiMeter – fair benchmarks for local AI models" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Obeidax91/Token-MultiMeter/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Obeidax91/Token-MultiMeter?include_prereleases&label=release&color=2DD4BF&style=flat-square"></a>
  <a href="https://pypi.org/project/tokenmultimeter/"><img alt="PyPI" src="https://img.shields.io/pypi/v/tokenmultimeter?label=pypi&color=3B82F6&style=flat-square"></a>
  <img alt="Status" src="https://img.shields.io/badge/status-beta-F59E0B?style=flat-square">
  <img alt="Platforms" src="https://img.shields.io/badge/Windows%20·%20macOS%20·%20Linux-1F2937?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10+-3B82F6?style=flat-square&logo=python&logoColor=white">
  <img alt="Ollama" src="https://img.shields.io/badge/works%20with-Ollama-111827?style=flat-square">
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-A855F7?style=flat-square"></a>
</p>

<p align="center">
  <b>Which computer runs your local AI model best, and what does one million tokens really cost?</b><br>
  TokenMultiMeter measures speed, power, temperature and cost per token, on one computer or on many at once, and checks that the comparison is fair.<br>
  <sub>Like a multimeter for electronics, just for tokens.</sub>
</p>

<p align="center">
  <a href="https://github.com/Obeidax91/Token-MultiMeter/releases"><b>⬇&nbsp; Download</b></a> &nbsp;·&nbsp;
  <a href="#-watch-the-intro--tutorial"><b>▶&nbsp; Video</b></a> &nbsp;·&nbsp;
  <a href="#-quick-start"><b>🚀&nbsp; Quick start</b></a> &nbsp;·&nbsp;
  <a href="#-deutsch"><b>🇩🇪&nbsp; Deutsch</b></a>
</p>

<br>

## ▶ Watch the intro & tutorial

<p align="center">
  <a href="docs/video/TokenMultiMeter-Intro-and-Tutorial.mp4">
    <img src="docs/media/video-poster.png" alt="TokenMultiMeter intro and tutorial video (4 min)" width="85%">
  </a>
  <br><sub>4 minutes, English, no sound needed. Values in the video are demo data.</sub>
</p>

<br>

## ✨ What TokenMultiMeter does

<table>
<tr>
<td width="33%" valign="top">

### ⚡ Speed
Load time, answer speed (tokens per second) and prompt reading speed, the number that matters for RAG and long documents.

</td>
<td width="33%" valign="top">

### 🔌 Power
Watts in three states: no model, model loaded but idle, and model answering. Read from the real sensors: NVIDIA, AMD and Apple Silicon.

</td>
<td width="33%" valign="top">

### 💶 Cost per token
Energy and cost per **1 million tokens**, from your electricity price, optionally including the purchase price of each device, compared with a cloud price.

</td>
</tr>
<tr>
<td valign="top">

### 🌡️ Sustained load
Several long answers in a row show whether a computer heats up and slows down (throttling).

</td>
<td valign="top">

### 🖧 Many computers
Start TokenMultiMeter as a **helper** on other computers. The control center finds them on the home network and measures all of them at the same time.

</td>
<td valign="top">

### ⚖️ Fair comparison
Same model file, same Ollama version, same settings, no swap, no background load. TokenMultiMeter checks all of it and warns you if something differs.

</td>
</tr>
</table>

<p align="center">
  <img src="docs/media/live.gif" alt="Live chart during a measurement" width="85%">
</p>

<br>

## 🖥️ A look inside

<p align="center">
  <img src="docs/media/main-window.png" alt="TokenMultiMeter main window after a measurement" width="100%">
  <br><sub><b>Main window:</b> test plan, computers, live values, live chart, comparison and log in one view.</sub>
</p>

<table>
<tr>
<td width="50%" align="center" valign="top">
  <img src="docs/media/role.png" alt="Choose control center or helper" width="100%">
  <br><sub><b>Two roles:</b> control center or helper</sub>
</td>
<td width="50%" align="center" valign="top">
  <img src="docs/media/helper.png" alt="Helper window with code" width="62%">
  <br><sub><b>Helper:</b> shows a 4-digit code for the control center</sub>
</td>
</tr>
<tr>
<td align="center" valign="top">
  <img src="docs/media/report.png" alt="HTML report" width="88%">
  <br><sub><b>Report:</b> a web page you can print as PDF</sub>
</td>
<td align="center" valign="top">
  <img src="docs/media/result-card.png" alt="Result image to share" width="88%">
  <br><sub><b>Result image:</b> ready to share</sub>
</td>
</tr>
</table>

<p align="center">
  <img src="docs/media/manual.png" alt="Built-in manual" width="100%">
  <br><sub><b>Built-in manual</b> in English and German (F1), plus a short tour on first start. Hover over anything for an explanation.</sub>
</p>

<br>

## 🚀 Quick start

**1. Install [Ollama](https://ollama.com) and pull a model**

```bash
ollama pull qwen3:14b
```

**2. Get TokenMultiMeter** from [Releases](https://github.com/Obeidax91/Token-MultiMeter/releases)

| System | File | First start |
|---|---|---|
| Windows | `TokenMultiMeter-…-Windows-x64.exe` | Double-click. On the SmartScreen warning: *More info → Run anyway* |
| macOS (Apple Silicon) | `TokenMultiMeter-…-macOS-arm64.zip` | Unzip, right-click → *Open* → *Open* |
| macOS (Intel) | `TokenMultiMeter-…-macOS-x64.zip` | Unzip, right-click → *Open* → *Open* |
| Linux | `TokenMultiMeter-…-Linux-x64.tar.gz` | Unpack, run `./TokenMultiMeter/TokenMultiMeter` |

**Or install with pip** (Python 3.10+ with Tkinter)

```bash
pip install tokenmultimeter
tokenmultimeter
```

**3. Measure**

1. Open TokenMultiMeter and choose **Control center**.
2. Optional: on every other computer, open TokenMultiMeter and choose **Helper**. It appears in the control center automatically. Enter the 4-digit code once.
3. Pick a model and click **Start test**. Results, report and raw data are saved in `~/TokenMultiMeter`.

<details>
<summary><b>Run from source</b></summary>

```bash
git clone https://github.com/Obeidax91/Token-MultiMeter.git
cd Token-MultiMeter
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python tokenmultimeter.py
```

| Command | What it does |
|---|---|
| `python tokenmultimeter.py` | Choose the role at start |
| `python tokenmultimeter.py --central` | Start directly as control center |
| `python tokenmultimeter.py --helper` | Start directly as helper |
| `python tokenmultimeter.py --helper --console` | Helper without window (e.g. over SSH) |
| `python tokenmultimeter.py --cli` | Measure without a user interface |
| `--model qwen3:14b` · `--name "My PC"` · `--quick` | Model, device name, short trial run |

On Linux, tkinter may need `sudo apt install python3-tk`. On macOS with Homebrew: `brew install python-tk`.

</details>

<details>
<summary><b>Try it without a model</b></summary>

A small fake Ollama server is included for testing the interface:

```bash
python tools/fake_ollama.py --port 11500 &
PRUEFSTAND_DEMO=dell python tokenmultimeter.py --central --ollama http://127.0.0.1:11500
```

</details>

<details>
<summary><b>Build the apps yourself</b></summary>

```bash
pip install -r requirements-build.txt
python build_app.py
```

Every platform has to be built on itself. GitHub Actions does this automatically: pushing a tag like `v0.3.0` builds Windows, macOS and Linux and attaches the files to a release.

</details>

<br>

## 📊 What you get

| File | Content |
|---|---|
| `report.html` | Full report with charts, fairness check and all values (print as PDF) |
| `result.png` | Result image to share |
| `raw_data.json` | Every measurement for your own analysis |
| `data_points.csv` | Power, temperature, clock and speed over time |

**How the cost is calculated**

```
energy per 1M tokens (kWh) = power while answering (W) ÷ tokens per second × 1,000,000 ÷ 3,600,000
cost per 1M tokens         = energy × electricity price  (+ purchase price spread over lifetime and usage hours)
```

<br>

## 🔒 Privacy

- Reports contain **no host names, user names, paths or IP addresses**. They are meant to be shared.
- TokenMultiMeter sends **nothing to the internet**. Control center and helpers only talk inside your home network.
- Ports: **8765 TCP** (helper) and **8766 UDP** (discovery).
- On macOS, power values come from `powermetrics`, which needs your password. It is used only for that and never stored.

<br>

## 🧪 Beta

This is the first public version. It has been tested on Ubuntu and macOS (Apple Silicon); Windows and NVIDIA multi-GPU setups need more real-world testing.

**Feedback is very welcome.** Found a bug or have an idea? Open an [issue](https://github.com/Obeidax91/Token-MultiMeter/issues) and, if possible, attach the `raw_data.json` of the run.

<br>

## 🇩🇪 Deutsch

<details>
<summary><b>Kurzbeschreibung auf Deutsch</b></summary>

<br>

**TokenMultiMeter** misst fair und wiederholbar, wie schnell und wie sparsam lokale KI-Modelle (über Ollama) auf deinen Rechnern laufen: Ladezeit, Antworttempo, Lesetempo, Strom in drei Zuständen, Temperatur, Dauerlast und **Kosten pro 1 Million Token**, auf Wunsch inklusive Kaufpreis der Geräte.

**So geht's**

1. [Ollama](https://ollama.com) installieren und ein Modell laden: `ollama pull qwen3:14b`
2. TokenMultiMeter unter [Releases](https://github.com/Obeidax91/Token-MultiMeter/releases) herunterladen oder mit `pip install tokenmultimeter` installieren und als **Zentrale** starten
3. Optional auf weiteren Rechnern TokenMultiMeter als **Helfer** starten. Die Zentrale findet sie im Heimnetz automatisch, der 4-stellige Code wird einmal eingegeben
4. Modell wählen, **Test starten**. Bericht, Ergebnisbild und Rohdaten landen in `~/TokenMultiMeter`

Die Oberfläche und die **eingebaute Bedienungsanleitung** (F1) gibt es auf Deutsch und Englisch, umschaltbar oben rechts. Beim ersten Start führt eine kurze Tour durch das Programm.

**Datenschutz:** Berichte enthalten keine Rechner- oder Benutzernamen, Pfade oder IP-Adressen. TokenMultiMeter sendet nichts ins Internet.

**Beta:** Über Feedback freue ich mich sehr, am besten als [Issue](https://github.com/Obeidax91/Token-MultiMeter/issues).

</details>

<br>

## 📄 License

[MIT](LICENSE). Free to use, change and share.

<p align="center"><sub>Made with care for everyone running AI on their own hardware.</sub></p>
