import ctypes
import os
from pathlib import Path
import subprocess
import sys

from core.paths import ROOT

LIB = Path.home() / 'Library/Application Support/Duyum'

# Darwin sys/resource.h, RUSAGE_INFO_V0. The footprint includes compressed memory.
class _Usage(ctypes.Structure):
    _fields_ = [('uuid', ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64) for name in (
            'user', 'system', 'idle_wakes', 'interrupt_wakes', 'pageins',
            'wired', 'resident', 'footprint', 'start', 'exit')
    ]


def memory_bytes():
    proc = ctypes.CDLL('/usr/lib/libproc.dylib')
    pid = os.getpid()
    children = (ctypes.c_int * 64)()
    count = proc.proc_listchildpids(pid, children, ctypes.sizeof(children))
    usage = _Usage()
    if proc.proc_pid_rusage(pid, 0, ctypes.byref(usage)) != 0:
        return None
    total = usage.footprint
    for child in children[:max(0, count)]:
        if child > 0 and proc.proc_pid_rusage(child, 0, ctypes.byref(usage)) == 0:
            total += usage.footprint
    return total


def app_version():
    if getattr(sys, 'frozen', False):
        from Foundation import NSBundle
        return NSBundle.mainBundle().objectForInfoDictionaryKey_('CFBundleShortVersionString')
    return os.environ.get('DUYUM_VERSION') or (ROOT / 'VERSION').read_text().strip()


def open_folder(folder):
    subprocess.run(['/usr/bin/open', folder], check=True)


def copy(text):
    import AppKit
    board = AppKit.NSPasteboard.generalPasteboard()
    board.clearContents()
    return bool(board.setString_forType_(text, AppKit.NSPasteboardTypeString))


def window_theme(window, name, color):
    import AppKit
    def apply():
        appearance = AppKit.NSAppearanceNameAqua if name == 'light' else AppKit.NSAppearanceNameDarkAqua
        window.setAppearance_(AppKit.NSAppearance.appearanceNamed_(appearance))
        rgb = bytes.fromhex(color[1:])
        window.setBackgroundColor_(AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(
            rgb[0]/255, rgb[1]/255, rgb[2]/255, 1))
        window.setTitlebarAppearsTransparent_(True)
    AppKit.NSOperationQueue.mainQueue().addOperationWithBlock_(apply)
