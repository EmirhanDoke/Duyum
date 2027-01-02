"""Offline tests. Build the pinned native library with bash compile.sh first."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import unittest

import app
from core import engine
from core import tiny_asr


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.api = app.Bridge(self.folder)

    def test_switch_persists_without_downloading(self):
        self.assertEqual(self.api._engine, 'tinyasr')
        self.api.set_engine('whisper')
        self.assertEqual(app.Bridge(self.folder)._engine, 'whisper')
        with patch.object(engine, 'release_whisper') as release, patch.object(engine, 'download_model') as download:
            self.api.set_engine('tinyasr')
            release.assert_called_once()
            download.assert_not_called()
        self.assertEqual(app.Bridge(self.folder)._engine, 'tinyasr')
        self.assertRaises(ValueError, self.api.set_engine, 'unknown')
        self.assertRaises(ValueError, self.api.download_model, 'auto')
        self.assertRaises(ValueError, self.api.start, 'live', 'auto', False, False)
        self.assertRaises(ValueError, self.api.model_info, '../invalid')
        self.assertEqual(set(tiny_asr.PACKS), set(app.LANGS) - {'auto'})
        (self.folder / '.engine').write_bytes(b'\xff')
        self.assertEqual(app.Bridge(self.folder)._engine, 'tinyasr')

    def test_language_pack_status(self):
        self.api.set_engine('tinyasr')
        available = set()
        with patch.object(tiny_asr, 'cached', side_effect=available.__contains__):
            size = self.api.model_info('tr')['size']
            self.assertFalse(self.api.model_info('tr')['ready'])
            available.add(tiny_asr.VAD)
            self.assertLess(self.api.model_info('tr')['size'], size)
            available.add('tr-az.tzf.gz')
            self.assertTrue(self.api.model_info('tr')['ready'])
            self.assertFalse(self.api.model_info('en')['ready'])
            available.add('en-es-it-pt.tzf.gz')
            self.assertTrue(self.api.model_info('es')['ready'])

    def test_manual_download_blocks_start_and_recovers(self):
        self.api.set_engine('tinyasr')
        def fail(lang):
            self.assertEqual(lang, 'tr')
            self.assertRaises(ValueError, self.api.set_engine, 'whisper')
            self.assertRaises(ValueError, self.api.start, 'live', 'tr', False, False)
            self.assertRaises(ValueError, self.api.download_model, 'tr')
            raise OSError('offline')
        with patch.object(tiny_asr, 'download', side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, 'indirilemedi'):
                self.api.download_model('tr')
        with patch.object(tiny_asr, 'cached', return_value=True), patch.object(tiny_asr, 'download'):
            self.assertTrue(self.api.download_model('tr')['ready'])
        self.api.set_engine('whisper')

    def test_auto_download_and_cleanup(self):
        self.api._file = self.folder / 'recording.wav'
        self.api._file.touch()
        calls = []
        def fetch(lang):
            self.assertRaises(ValueError, self.api.set_engine, 'whisper')
            calls.append(lang)
        with patch.object(tiny_asr, 'cached', side_effect=lambda name: bool(calls)), \
             patch.object(tiny_asr, 'download', side_effect=fetch), \
             patch.object(tiny_asr, 'Recognizer') as model, patch.object(engine, 'vad_model'), \
             patch.object(engine, 'file_audio', side_effect=lambda *a: (x for x in ())):
            for _ in range(2):
                self.api.start('file', 'tr', False, False)
                self.api._thread.join(3)
                self.assertEqual(self.api.state()['status'], 'done', self.api._error)
            self.assertEqual(calls, ['tr'])
            self.assertEqual(model.return_value.close.call_count, 2)

    @unittest.skipIf(app.WINDOWS, 'MLX')
    def test_whisper_download_only_if_missing(self):
        with patch('core.engine.whisper.model_dir', side_effect=[None, 'path', 'path', 'path']), \
             patch('huggingface_hub.snapshot_download') as fetch:
            engine.download_model('whisper', 'auto')
            engine.download_model('whisper', 'tr')
            fetch.assert_called_once()

    def test_library_abi(self):
        self.assertEqual(tiny_asr.library().tinyasr_version(), 10)

    def test_streams_are_independent(self):
        import numpy as np
        rec = tiny_asr.Recognizer.__new__(tiny_asr.Recognizer)
        rec.lib, rec.model, rec.lang, rec.drafts, rec.err = Mock(), 1, b'tr', {}, bytearray(16)
        rec.lib.tinyasr_session_new.side_effect = [101, 102]
        rec.lib.tinyasr_session_push.return_value = b'[{"type":"partial","open":[{"text":"test"}],"tail":[]}]'
        pcm = np.zeros(32000, dtype=np.float32)
        for src, n in [('Sen', 16000), ('Kişi 1', 16000), ('Sen', 32000)]:
            self.assertEqual(rec.decode(pcm[:n], src, 0, False), 'test')
        self.assertEqual([c.args[2] for c in rec.lib.tinyasr_session_push.call_args_list], [16000]*3)
        with patch.object(rec, '_final', return_value=[{'text': 'son'}]):
            self.assertEqual(rec.decode(pcm, 'Sen', 0, True), 'son')
        self.assertEqual(list(rec.drafts), ['Kişi 1'])
        rec.close()
        self.assertEqual(rec.lib.tinyasr_session_free.call_count, 2)
        rec.lib.tinyasr_free.assert_called_once_with(1)


if __name__ == '__main__':
    unittest.main()
