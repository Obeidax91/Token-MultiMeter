"""Verhindert Ruhezustand und App Nap, solange TokenMultiMeter misst.
Keeps the computer (and on macOS the app itself) awake while TokenMultiMeter runs.

macOS:   caffeinate + NSProcessInfo-Aktivität (sonst drosselt „App Nap“ den Helfer im Hintergrund)
Windows: SetThreadExecutionState
Linux:   systemd-inhibit, falls vorhanden
"""
import ctypes
import ctypes.util
import os
import shutil
import subprocess
import sys

_done = False
_keep = []  # Referenzen halten, damit nichts vom Garbage Collector entfernt wird


def _mac_activity():
    objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
    ctypes.cdll.LoadLibrary(ctypes.util.find_library("Foundation"))
    objc.objc_getClass.restype = ctypes.c_void_p
    objc.sel_registerName.restype = ctypes.c_void_p
    msg = objc.objc_msgSend
    msg.restype = ctypes.c_void_p
    msg.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    pinfo = msg(objc.objc_getClass(b"NSProcessInfo"), objc.sel_registerName(b"processInfo"))
    msg.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p]
    reason = msg(objc.objc_getClass(b"NSString"), objc.sel_registerName(b"stringWithUTF8String:"), b"TokenMultiMeter measurement")
    msg.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p]
    # NSActivityUserInitiated | NSActivityLatencyCritical
    token = msg(pinfo, objc.sel_registerName(b"beginActivityWithOptions:reason:"), 0x00FFFFFF | 0xFF00000000, reason)
    msg.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    msg(token, objc.sel_registerName(b"retain"))
    _keep.append(token)


def keep_awake():
    global _done
    if _done:
        return
    _done = True
    try:
        if sys.platform == "darwin":
            if shutil.which("caffeinate"):
                _keep.append(subprocess.Popen(["caffeinate", "-dimsu", "-w", str(os.getpid())],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            _mac_activity()
        elif os.name == "nt":
            ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x00000001, 0x00000002
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
        elif shutil.which("systemd-inhibit"):
            _keep.append(subprocess.Popen(
                ["systemd-inhibit", "--what=idle:sleep", "--who=TokenMultiMeter", "--why=Measurement",
                 "--mode=block", "sh", "-c", f"while kill -0 {os.getpid()} 2>/dev/null; do sleep 5; done"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    except Exception:  # noqa: Wachhalten ist ein Extra, nie ein Grund abzustürzen
        pass
