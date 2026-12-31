"""macOS installer checks. Never modify the installed application or Keychain."""
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import install_macos as installer


class InstallerTests(unittest.TestCase):
    def test_install_then_update(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / 'installed'
            staged = Path(folder) / 'staged'
            staged.mkdir()
            (staged / 'old').touch()
            installer.replace(staged, app, False)
            staged.mkdir()
            (staged / 'new').touch()
            with self.assertRaises(FileExistsError):
                installer.replace(staged, app, False)
            self.assertTrue((app / 'old').exists())
            installer.replace(staged, app, True)
            self.assertTrue((app / 'new').exists())
            self.assertTrue((staged / 'old').exists())

    def test_refuse_unrelated_app(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(installer, 'APP', Path(folder)):
            info = Path(folder) / 'Contents/Info.plist'
            info.parent.mkdir()
            info.write_bytes(plistlib.dumps({'CFBundleIdentifier': 'other.app'}))
            with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1)):
                with self.assertRaisesRegex(SystemExit, 'farklı bir uygulama'):
                    installer.check_destination('')

    def test_missing_or_ambiguous_identity(self):
        entry = '1) ' + 'A' * 40 + ' "Duyum Local Code Signing"\n'
        for listing in ('', entry * 2):
            with patch('subprocess.check_output', return_value=listing):
                with self.assertRaises(SystemExit):
                    installer.identity()

    def test_installed_identities(self):
        signer = installer.identity()
        for target, identifier in [
            (installer.APP, installer.BUNDLE),
            (installer.APP / 'Contents/Frameworks/DuyumCapture', installer.BUNDLE + '.capture'),
            (installer.APP / 'Contents/Frameworks/DuyumSpeakers', installer.BUNDLE + '.speakers'),
        ]:
            installer.verify(target, identifier, signer)
            details = subprocess.check_output(
                [installer.CODESIGN, '-d', '-r-', target], stderr=subprocess.STDOUT, text=True)
            expected = 'designated => ' + installer.requirement(identifier, signer.lower())
            self.assertIn(expected, details.splitlines())


if __name__ == '__main__':
    unittest.main()
