import os
import sysconfig
from importlib.metadata import distribution
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files,collect_dynamic_libs
src = Path(SPECPATH)
work = src / 'work'
# Keep the same notices in both installation modes and in packages built from the app.
notices = [
    (str(src/'LICENSE'), '.'),
    (str(src/'THIRD_PARTY_NOTICES.md'), '.'),
    (str(src/'licenses/*.txt'), 'licenses'),
    (str(src/'ui/dist/ui-licenses.md'), 'licenses/ui'),
    (str(src/'ui/node_modules/@fontsource-variable/inter/LICENSE'), 'licenses/ui/Inter'),
    (str(src/'ui/node_modules/tailwindcss/LICENSE'), 'licenses/ui/Tailwind'),
]
python_license = Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'
if python_license.is_file():
    notices.append((str(python_license), 'licenses/python/CPython'))

# Wheel authors may ship notices in dist-info/licenses or beside the module.
for line in (src/'requirements.lock').read_text().splitlines():
    name, pinned, _ = line.partition('==')
    if not pinned or name in ('torch', 'torchvision', 'torchaudio'):
        continue
    dist = distribution(name)
    for file in dist.files or ():
        if '..' in file.parts or file.is_absolute():
            continue
        if ('.dist-info/licenses/' in str(file) or
                file.name.lower().startswith(('license', 'copying', 'notice', 'thirdpartynotices'))
                and file.suffix.lower() in ('', '.txt', '.md', '.rst')):
            target = Path('licenses/python') / name / file.parent
            notices.append((str(file.locate()), str(target)))

a = Analysis([str(src/'app.py')],pathex=[str(src)],
    binaries=[(str(work/name),'.') for name in ('DuyumCapture','DuyumSpeakers','libtinyasr.dylib')] + collect_dynamic_libs('mlx'),
    datas=notices + [(str(work/'models/Sortformer_v2.1.mlmodelc'),'models/Sortformer_v2.1.mlmodelc'),
           (str(src/'ui/dist/index.html'),'ui/dist'),(str(src/'vad.onnx'),'.')]
          + collect_data_files('mlx_whisper',subdir='assets')
          + collect_data_files('mlx',includes=['**/*.metallib']),
    hiddenimports=['webview.platforms.cocoa','AppKit','Quartz','WebKit','mlx.core','mlx._reprlib_fix','mlx.__array_api_info','mlx.utils','mlx.optimizers','mlx.nn','mlx_whisper.transcribe'],
    excludes=['torch','torchvision','torchaudio','IPython','matplotlib','tkinter','pytest','pandas','sympy','scipy.test'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [],exclude_binaries=True, name='Duyum',console=False,upx=False)
coll = COLLECT(exe,a.binaries,a.datas,upx=False,name='Duyum-bin')
app = BUNDLE(coll,name='Duyum.app',icon=str(work/'Duyum.icns'),bundle_identifier='local.duyum.transcript',
    info_plist={'LSMinimumSystemVersion':'15.0','NSHighResolutionCapable':True,
    'NSMicrophoneUsageDescription':'Kendi sesinizi de toplantı metnine eklemek için mikrofon erişimi gerekir.',
    'NSAudioCaptureUsageDescription':'Toplantıdaki sesleri Mac üzerinde metne çevirmek için sistem sesi gerekir.',
    'NSScreenCaptureUsageDescription':'Yalnızca toplantı sesini almak için sistem sesi erişimi gerekir. Görüntü kaydedilmez.',
    'CFBundleShortVersionString':os.environ.get('DUYUM_VERSION') or (src/'VERSION').read_text().strip(),
    'CFBundleVersion':os.environ.get('DUYUM_BUILD_NUMBER', '10'),
    'CFBundleDevelopmentRegion':'tr'})
