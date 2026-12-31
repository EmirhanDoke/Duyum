from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files,collect_dynamic_libs
src = Path(SPECPATH)
work = src / 'work'
a = Analysis([str(src/'app.py')],pathex=[str(src)],
    binaries=[(str(work/name),'.') for name in ('DuyumCapture','DuyumSpeakers')] + collect_dynamic_libs('mlx'),
    datas=[(str(work/'models/Sortformer_v2.1.mlmodelc'),'models/Sortformer_v2.1.mlmodelc'),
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
    'CFBundleShortVersionString':'1.1.0','CFBundleVersion':'2','CFBundleDevelopmentRegion':'tr'})
