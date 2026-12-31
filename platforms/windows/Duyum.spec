from PyInstaller.utils.hooks import collect_dynamic_libs, copy_metadata
import sys
from pathlib import Path

src = Path(SPECPATH).resolve().parents[1]
work = src / 'work'
sys.path.insert(0, str(src))
from platforms.notices import bundle_notices

notices = bundle_notices(src, 'requirements-windows.lock')
a = Analysis(
    [str(src/'app.py')], pathex=[str(src)],
    binaries=[(str(work/name), '.') for name in ('DuyumCapture.exe', 'tinyasr.dll')]
             + collect_dynamic_libs('webview') + collect_dynamic_libs('onnxruntime'),
    datas=notices + copy_metadata('pywhispercpp') + [
        (str(src/'VERSION'), '.'), (str(src/'ui/dist/index.html'), 'ui/dist'),
        (str(src/'vad.onnx'), '.'),
    ],
    hiddenimports=['webview.platforms.winforms', 'webview.platforms.edgechromium',
                   'clr', 'pythonnet', 'clr_loader', '_pywhispercpp', '_portaudiowpatch'],
    excludes=['platforms.macos', 'torch', 'IPython', 'tkinter', 'pytest', 'pandas', 'matplotlib'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Duyum', console=False,
          icon=str(src/'docs/duyum.png'), upx=False)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name='Duyum')
