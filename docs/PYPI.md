# TokenMultiMeter

**Fair benchmarks for local AI models (Ollama).** Which computer runs your local model best, and what does one million tokens really cost?

![TokenMultiMeter main window](https://raw.githubusercontent.com/Obeidax91/Token-MultiMeter/main/docs/media/main-window.png)

TokenMultiMeter measures **speed** (load time, answer speed, prompt reading), **power** in three states, **temperature** and throttling under sustained load, and **energy and cost per 1 million tokens**, on one computer or on many at once. A fairness check makes sure every computer runs the same model with the same settings.

## Install

```bash
pip install tokenmultimeter
tokenmultimeter
```

Requirements: Python 3.10+ with Tkinter, and [Ollama](https://ollama.com) with at least one model (`ollama pull qwen3:14b`).

- Linux: `sudo apt install python3-tk` if Tkinter is missing
- macOS with Homebrew Python: `brew install python-tk`

## Usage

| Command | What it does |
|---|---|
| `tokenmultimeter` | Choose the role at start |
| `tokenmultimeter --central` | Control center: measures this computer and all helpers |
| `tokenmultimeter --helper` | Helper on another computer in your home network |
| `tokenmultimeter --helper --console` | Helper without window (e.g. over SSH) |
| `tokenmultimeter --cli` | Measure without a user interface |

The full manual is built in (F1), in English and German.

Ready-made apps for Windows, macOS and Linux, a video tutorial and the source code: **[github.com/Obeidax91/Token-MultiMeter](https://github.com/Obeidax91/Token-MultiMeter)**

## Privacy

Reports contain no host names, user names, paths or IP addresses. TokenMultiMeter sends nothing to the internet.

MIT License
