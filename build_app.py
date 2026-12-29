#!/usr/bin/env python3
"""Baut TokenMultiMeter als ausführbare Datei für das aktuelle Betriebssystem.
Builds TokenMultiMeter as an executable for the current operating system.

    pip install -r requirements-build.txt
    python build_app.py

Ergebnis / output: dist/TokenMultiMeter-<version>-<system>.(zip|exe|tar.gz)
"""
import os
import platform
import shutil
import subprocess
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tmm_app import __version__  # noqa: E402

SYS = platform.system()
ARCH = platform.machine().lower().replace("x86_64", "x64").replace("amd64", "x64").replace("aarch64", "arm64")
SEP = ";" if SYS == "Windows" else ":"


def run():
    shutil.rmtree("build", ignore_errors=True)
    shutil.rmtree("dist", ignore_errors=True)
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", "TokenMultiMeter",
            "--collect-data", "customtkinter",
            "--add-data", f"assets{SEP}assets",
            "--hidden-import", "PIL._tkinter_finder"]
    if SYS == "Windows":
        args += ["--onefile", "--icon", "assets/tokenmultimeter.ico"]
    elif SYS == "Darwin":
        args += ["--icon", "assets/tokenmultimeter.icns", "--osx-bundle-identifier", "io.github.obeidax91.tokenmultimeter"]
    else:
        args += ["--onefile"]
    args.append("tokenmultimeter.py")
    print(" ".join(args))
    subprocess.check_call(args)

    name = f"TokenMultiMeter-{__version__}-{ {'Darwin': 'macOS', 'Windows': 'Windows', 'Linux': 'Linux'}[SYS] }-{ARCH}"
    os.chdir("dist")
    if SYS == "Windows":
        out = name + ".exe"
        os.replace("TokenMultiMeter.exe", out)
    elif SYS == "Darwin":
        out = name + ".zip"
        subprocess.check_call(["ditto", "-c", "-k", "--keepParent", "TokenMultiMeter.app", out])
    else:
        out = name + ".tar.gz"
        with tarfile.open(out, "w:gz") as tar:
            tar.add("TokenMultiMeter", arcname="TokenMultiMeter/TokenMultiMeter")
            tar.add("../assets/tokenmultimeter_256.png", arcname="TokenMultiMeter/tokenmultimeter.png")
            tar.add("../packaging/tokenmultimeter.desktop", arcname="TokenMultiMeter/tokenmultimeter.desktop")
    print("\nFertig / done:", os.path.abspath(out))


if __name__ == "__main__":
    run()
