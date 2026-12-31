import ctypes
import os
from pathlib import Path
import sys

from core.paths import ROOT

LIB = Path(os.environ['LOCALAPPDATA']) / 'Duyum'


def app_version():
    if not getattr(sys, 'frozen', False) and os.getenv('DUYUM_VERSION'):
        return os.environ['DUYUM_VERSION']
    return (ROOT / 'VERSION').read_text(encoding='utf-8').strip()


def window_theme(window, name, color):
    # DWMWA_USE_IMMERSIVE_DARK_MODE on Windows 11.
    dark = ctypes.c_int(name != 'light')
    handle = ctypes.c_void_p(window.Handle.ToInt64())
    ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(dark), ctypes.sizeof(dark))


def memory_bytes():
    import psutil
    proc = psutil.Process()
    total = proc.memory_info().rss
    for child in proc.children(recursive=True):
        try:
            total += child.memory_info().rss
        except psutil.Error:
            pass
    return total


def copy(text):
    import pyperclip
    pyperclip.copy(text)
    return True


def open_folder(folder):
    os.startfile(folder)
