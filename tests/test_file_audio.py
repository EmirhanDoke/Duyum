"""Native file decoding tests. All input is synthetic and temporary."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
import wave

import numpy as np

from core import engine


class FileAudioTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'İki kanal.wav'

    def write(self, samples, rate):
        with wave.open(str(self.path), 'wb') as out:
            out.setparams((samples.shape[1], 2, rate, 0, 'NONE', ''))
            out.writeframes(samples.astype('<i2').tobytes())

    def decode(self, path):
        durations, children = [], []
        chunks = list(engine.file_audio(path, threading.Event(), durations.append, children.append))
        self.assertIsNone(children[-1])
        self.assertEqual(children[0].returncode, 0)
        self.assertEqual(len(durations), 1)
        self.assertAlmostEqual(chunks[-1][2], durations[0], delta=1/engine.RATE)
        return np.frombuffer(b''.join(chunk[1] for chunk in chunks), '<f4')

    def test_mono_tail(self):
        for count in (8192, 16007):
            pcm = np.arange(count).reshape(-1, 1)
            self.write(pcm, 16000)
            np.testing.assert_allclose(self.decode(self.path), pcm[:, 0]/32768, atol=1e-6)

    def test_downmix_and_resample(self):
        t = np.arange(48000)[:, None]/48000
        self.write(24000*np.sin(2*np.pi*t*[440, 880]), 48000)
        for ext, fmt, codec in [('wav', None, None), ('flac', 'flac', 'flac'),
                                ('m4a', 'm4af', 'aac'), ('mp4', 'mp4f', 'aac')]:
            with self.subTest(ext=ext):
                path = self.path.with_suffix('.'+ext)
                if fmt:
                    subprocess.run(['/usr/bin/afconvert', '-f', fmt, '-d', codec,
                                    self.path, path], check=True)
                samples = self.decode(path)
                self.assertEqual(len(samples), 16000)
                peaks = abs(np.fft.rfft(samples))[[440, 880]]/8000
                self.assertTrue(np.all(peaks > .2), peaks)

    def test_invalid_file(self):
        self.path.write_bytes(b'invalid')
        with self.assertRaisesRegex(RuntimeError, 'Dosya açılamadı'):
            self.decode(self.path)

    def test_cancel(self):
        self.write(np.zeros((160000, 1)), 16000)
        stop, children = threading.Event(), []
        stream = engine.file_audio(self.path, stop, lambda total: None, children.append)
        next(stream)
        stop.set()
        self.assertEqual(list(stream), [])
        self.assertIsNone(children[-1])
        self.assertIsNotNone(children[0].returncode)


if __name__ == '__main__':
    unittest.main()
