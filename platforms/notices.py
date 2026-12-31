import sysconfig
from importlib.metadata import distribution
from pathlib import Path


def bundle_notices(src, lock):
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
    for line in (src/lock).read_text(encoding='utf-8').splitlines():
        name, pinned, _ = line.partition('==')
        if not pinned or name in ('torch', 'torchvision', 'torchaudio'):
            continue
        dist = distribution(name)
        for file in dist.files or ():
            if '..' in file.parts or file.is_absolute():
                continue
            if ('.dist-info/licenses/' in file.as_posix() or
                    file.name.lower().startswith(('license', 'copying', 'notice', 'thirdpartynotices'))
                    and file.suffix.lower() in ('', '.txt', '.md', '.rst')):
                target = Path('licenses/python') / name / file.parent
                notices.append((str(file.locate()), str(target)))
    return notices
