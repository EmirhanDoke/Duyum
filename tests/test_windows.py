"""Run with Python 3.12. The native audio decoder requires platforms/windows/build.ps1."""
import hashlib
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
import wave

import numpy as np

from core import models
from platforms.windows import capture, whisper_cpp, rich_export


class AdapterTests(unittest.TestCase):
    def test_resample_stereo_in_chunks(self):
        stereo = np.tile(np.array([0.25, 0.75], '<f4'), 48000)
        mono = capture.Mono(48000, 2)
        chunks = [mono.convert(x.tobytes()) for x in np.array_split(stereo, 25)]
        pcm = np.frombuffer(b''.join(chunks) + mono.convert(b'', last=True), '<f4')
        self.assertEqual(len(pcm), 16000)
        np.testing.assert_allclose(pcm[500:-500], .5, atol=.001)

    def test_loopback_and_mic_drain_on_stop(self):
        stop, ready = threading.Event(), Mock()
        pa = Mock(paInputOverflow=2, paComplete=1, paContinue=0)
        audio = pa.PyAudio.return_value
        audio.get_default_wasapi_loopback.return_value = dict(
            index=5, defaultSampleRate=48000, maxInputChannels=2)
        audio.get_default_wasapi_device.return_value = dict(
            index=1, defaultSampleRate=44100, maxInputChannels=1)

        def stream(**kw):
            def send():
                block = np.full(kw['frames_per_buffer']*kw['channels'],
                                kw['input_device_index']/10, np.float32).tobytes()
                for _ in range(25):
                    kw['stream_callback'](block, kw['frames_per_buffer'], {}, 0)
            return Mock(start_stream=send)

        audio.open.side_effect = stream
        with patch.dict(sys.modules, pyaudiowpatch=pa):
            packets = capture.live_audio('both', stop, ready, Mock(), Mock())
            first = next(packets)
            stop.set()
            received = [first, *packets]
        ready.assert_called_once()
        audio.terminate.assert_called_once()
        for src, value in (('Mikrofon', .1), ('Sistem', .5)):
            data = b''.join(raw for source, raw, _, _ in received if source == src)
            pcm = np.frombuffer(data, '<f4')
            self.assertEqual(len(pcm), 16000)
            np.testing.assert_allclose(pcm[500:-500], value, atol=.001)

    def test_mic_only_never_opens_loopback(self):
        stop = threading.Event()
        pa = Mock(paInputOverflow=2, paComplete=1, paContinue=0)
        audio = pa.PyAudio.return_value
        audio.get_default_wasapi_device.return_value = dict(
            index=9, defaultSampleRate=48000, maxInputChannels=1)
        def send(**kw):
            def begin():
                kw['stream_callback'](bytes(4800*4), 4800, {}, 0)
                stop.set()
            return Mock(start_stream=begin)
        audio.open.side_effect = send
        with patch.dict(sys.modules, pyaudiowpatch=pa):
            packets = list(capture.live_audio('microphone', stop, Mock(), Mock(), Mock()))
        audio.get_default_wasapi_loopback.assert_not_called()
        audio.get_default_wasapi_device.assert_called_once_with(d_in=True)
        self.assertEqual({p[0] for p in packets}, {'Mikrofon'})
        self.assertEqual(sum(len(p[1]) for p in packets), 1600*4)

    def test_cached_model_rejects_modified_weights(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'model'
            path.write_bytes(b'bad')
            asset = ('repo', 'rev', 'model', 3, hashlib.sha256(b'abc').hexdigest())
            with patch('huggingface_hub.try_to_load_from_cache', return_value=str(path)), \
                    patch('huggingface_hub.hf_hub_download', side_effect=lambda *a, **kw: path.write_bytes(b'abc')) as download:
                self.assertIsNone(models.cached(*asset))
                self.assertEqual(models.fetch(*asset), path)
                self.assertTrue(download.call_args.kwargs['force_download'])
                self.assertEqual(models.fetch(*asset), path)
                download.assert_called_once()

    def test_whisper_auto_and_explicit_language(self):
        model = Mock()
        model.transcribe.return_value = [Mock(text=' Duyum ')]
        pcm = np.zeros(16000, np.float32)
        for lang in ('tr', 'auto'):
            self.assertEqual(whisper_cpp.decode(pcm, model, lang), 'Duyum')
            model.transcribe.assert_called_with(pcm, language=lang)

    def test_no_time_rtf(self):
        raw = rich_export.rich_export([('Dosya', '', 'İlk'), ('Sen', '', 'Merhaba')], 'rtf', 'en')
        self.assertEqual(raw.count(br'\line '), 1)
        self.assertIn(br'\b\cf', raw)
        self.assertIn(br'You}\line Merhaba', raw)

    def test_unicode_rtf(self):
        rtf = rich_export.rich_export([('Kişi 1', '00:00:00', 'İzmir {\\test}')], 'rtf', 'en')
        self.assertIn(b'Speaker 1', rtf)
        self.assertIn(br'\u304?', rtf)
        self.assertNotIn(br'\test', rtf)


@unittest.skipUnless(sys.platform == 'win32', 'Windows runtime')
class NativeTests(unittest.TestCase):
    def test_user_interface(self):
        import app
        import pyaudiowpatch
        import pywhispercpp.model
        self.assertTrue(hasattr(pyaudiowpatch.PyAudio, 'get_default_wasapi_loopback'))
        self.assertTrue(app.desktop.memory_bytes() > 0)
        with tempfile.TemporaryDirectory() as folder:
            api = app.Bridge(Path(folder))
            self.assertEqual(api._engine, 'tinyasr')
            self.assertIn('data-platform="windows"', api._html())
            api.set_engine('whisper')
            self.assertEqual(app.Bridge(Path(folder))._engine, 'whisper')
            for omit in (True, False):
                rows = [dict(src='Kişi 1', start=1, text='İstanbul & İzmir'),
                        dict(src='Dosya', start=3, text='İkinci satır')]
                pdf = app.render(rows, 'pdf', omit_timestamps=omit)
                self.assertTrue(pdf.startswith(b'%PDF'))

    def test_media_foundation(self):
        from core.file_audio import file_audio
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'İki kanal.wav'
            with wave.open(str(path), 'wb') as out:
                out.setparams((2, 2, 48000, 0, 'NONE', ''))
                out.writeframes(np.tile(np.array([8192, 24576], '<i2'), 48000).tobytes())
            durations, children = [], []
            chunks = list(file_audio(path, threading.Event(), durations.append, children.append))
            samples = np.frombuffer(b''.join(raw for _, raw, _, _ in chunks), '<f4')
            self.assertEqual(len(samples), 16000)
            np.testing.assert_allclose(samples[500:-500], .5, atol=.001)
            self.assertAlmostEqual(durations[0], 1.)
            self.assertIsNone(children[-1])
            path.write_bytes(b'invalid')
            with self.assertRaises(RuntimeError):
                list(file_audio(path, threading.Event(), durations.append, children.append))


if __name__ == '__main__':
    unittest.main()
