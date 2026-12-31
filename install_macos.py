"""Build, sign and atomically install the local macOS app."""
import ctypes
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
APP = Path('/Applications/Duyum.app')
BUNDLE = 'local.duyum.transcript'
KEYCHAIN = Path.home() / 'Library/Keychains/login.keychain-db'
CODESIGN = '/usr/bin/codesign'
HELPERS = {'DuyumCapture': 'capture', 'DuyumSpeakers': 'speakers'}


def identity():
    # A local self-signed certificate does not require system-wide trust.
    listing = subprocess.check_output(
        ['/usr/bin/security', 'find-identity', '-p', 'codesigning', KEYCHAIN], text=True)
    matches = re.findall(r'\) ([0-9A-Fa-f]{40}) "Duyum Local Code Signing"', listing)
    if len(matches) != 1:
        sys.exit('Tek bir Duyum imzalama kimliği gerekli. İlk kurulum için README.md dosyasına bakın.')
    return matches[0]


def requirement(identifier, signer):
    return f'identifier "{identifier}" and certificate leaf = H"{signer}"'


def verify(path, identifier, signer):
    subprocess.run([CODESIGN, '--verify', '--strict', '--deep',
                    '-R=' + requirement(identifier, signer), path], check=True)


def sign(path, identifier, signer):
    subprocess.run([CODESIGN, '--force', '--timestamp=none', '--keychain', KEYCHAIN,
                    '--sign', signer, '--identifier', identifier,
                    '-r=designated => ' + requirement(identifier, signer), path], check=True)
    verify(path, identifier, signer)


def check_destination(signer):
    if subprocess.run(['/usr/bin/pgrep', '-x', 'Duyum'], stdout=subprocess.DEVNULL).returncode != 1:
        sys.exit('Önce Duyum’u ⌘Q ile kapatın. Kurulu sürüm değiştirilmedi.')
    if APP.is_symlink():
        sys.exit('Hedef bir sembolik bağlantı. Kurulum durduruldu.')
    if not APP.exists():
        return False
    info = plistlib.loads((APP / 'Contents/Info.plist').read_bytes())
    if info.get('CFBundleIdentifier') != BUNDLE:
        sys.exit('Hedefte farklı bir uygulama var. Kurulum durduruldu.')
    details = subprocess.check_output([CODESIGN, '-dv', APP], stderr=subprocess.STDOUT, text=True)
    # Allow migration from the old ad-hoc build, never switch certificates silently.
    if 'Signature=adhoc' not in details.splitlines():
        verify(APP, BUNDLE, signer)
    return True


def replace(staged, installed, upgrade):
    # Darwin renamex_np swaps two non-empty directories in one filesystem operation.
    rename = ctypes.CDLL(None, use_errno=True).renamex_np
    rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    RENAME_SWAP, RENAME_EXCL = 2, 4
    if rename(os.fsencode(staged), os.fsencode(installed), RENAME_SWAP if upgrade else RENAME_EXCL):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(installed))


def main():
    signer = identity()
    check_destination(signer)
    # A private, unindexed staging directory keeps partial builds out of Spotlight.
    with TemporaryDirectory(dir='/private/tmp', prefix='duyum-', suffix='.noindex') as tmp:
        subprocess.run([sys.executable, '-m', 'PyInstaller', '--distpath', tmp,
                        '--workpath', ROOT / 'work/freeze', '--noconfirm', 'platforms/macos/Duyum.spec'],
                       cwd=ROOT, check=True)
        staged = Path(tmp) / APP.name
        for name, suffix in HELPERS.items():
            sign(staged / 'Contents/Frameworks' / name, f'{BUNDLE}.{suffix}', signer)
        sign(staged, BUNDLE, signer)
        upgrade = check_destination(signer)
        replace(staged, APP, upgrade)
    print(f'Kuruldu: {APP}')


if __name__ == '__main__':
    main()
