## TokenMultiMeter 0.3.0 (Beta)

Fair benchmarks for local AI models running on Ollama: speed, power, temperature and cost per token, on one computer or many at once.


### Highlights
- Speed: load time, answer speed and prompt reading speed
- Power in three states (no model, loaded and idle, answering) from real sensors: NVIDIA, AMD, Apple Silicon
- Temperature, clock and throttling under sustained load
- Energy and cost per 1 million tokens, optionally including the purchase price of each device, compared with a cloud price
- Measure many computers at once: helpers are found automatically on the home network
- Fairness check: model file, Ollama version, settings, swap and background load
- Report as web page, result image to share, raw data as JSON and CSV
- Built-in manual and tour, English and German

### Also fixed
- Values in the result image no longer run over the edge
- Cleaner drawing of rounded shapes on fresh Linux installations

### Downloads
| System | File |
|---|---|
| Windows | `TokenMultiMeter-0.3.0-Windows-x64.exe` |
| macOS Apple Silicon | `TokenMultiMeter-0.3.0-macOS-arm64.zip` |
| macOS Intel | `TokenMultiMeter-0.3.0-macOS-x64.zip` |
| Linux | `TokenMultiMeter-0.3.0-Linux-x64.tar.gz` |

The apps are not signed yet. Windows: *More info → Run anyway*. macOS: right-click → *Open*.

Ollama must be installed: https://ollama.com

### Beta
Tested on Ubuntu and macOS (Apple Silicon). Windows and multi-GPU setups need more testing. Feedback and bug reports are very welcome under **Issues**.

The intro and tutorial video is attached below.
