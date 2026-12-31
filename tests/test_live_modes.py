"""Exercise both live modes without recording audio or loading MLX."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np

import app
import engine


class ModeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.api = app.Bridge(self.folder)

    def test_release_cache_on_exit_and_failure(self):
        mx = Mock()
        with patch.dict('sys.modules', {'mlx.core': mx}), patch.object(engine, 'load_engine'):
            with engine.inference_session():
                mx.clear_cache.assert_not_called()
            mx.clear_cache.assert_called_once()
            mx.clear_cache.reset_mock()
            with self.assertRaisesRegex(RuntimeError, 'decode'):
                with engine.inference_session():
                    raise RuntimeError('decode')
            mx.clear_cache.assert_called_once()

    def test_persistence_and_validation(self):
        self.assertEqual(self.api._live_mode(), 'standard')
        for mode in ('optimized', 'standard'):
            self.api.set_live_mode(mode)
            self.assertEqual(app.Bridge(self.folder)._live_mode(), mode)
            self.assertEqual(self.api.history(), [])
        with self.assertRaises(ValueError):
            self.api.set_live_mode('bad')
        (self.folder / '.live-mode').write_bytes(b'\xff')
        self.assertEqual(self.api._live_mode(), 'standard')

    def test_overlap_latest_draft_and_final_priority(self):
        started, ready = threading.Event(), threading.Event()
        seen = []

        def produce(send):
            send('A', 0, 0, 1, False)
            self.assertTrue(started.wait(2))
            send('B', 1, 1, 2, False)
            send('B', 2, 1, 3, False)
            send('A', 3, 0, 4, False)
            send('A', 4, 0, 5, True)
            ready.set()
            self.assertTrue(delivered.wait(2))

        def decode(src, n, start, end, final):
            seen.append((n, final))
            started.set()
            self.assertTrue(ready.wait(2))
            if n == 2:
                delivered.set()

        delivered = threading.Event()
        engine.parallel_live(produce, decode, lambda: None)
        self.assertEqual(seen, [(0, False), (4, True), (2, False)])

    def test_all_final_segments_are_drained(self):
        seen = []
        def produce(send):
            for i in range(32):
                send('Sistem', i, i, i+1, True)
        engine.parallel_live(produce, lambda src, i, *args: seen.append(i), self.fail)
        self.assertEqual(seen, list(range(32)))

    def test_errors_cross_threads(self):
        def failed_capture(send):
            raise RuntimeError('capture')
        with self.assertRaisesRegex(RuntimeError, 'capture'):
            engine.parallel_live(failed_capture, self.fail, self.fail)
        aborted = threading.Event()
        def produce(send):
            for i in range(20):
                send('Sistem', i, i, i+1, True)
        def fail_decode(*args):
            raise RuntimeError('decode')
        with self.assertRaisesRegex(RuntimeError, 'decode'):
            engine.parallel_live(produce, fail_decode, aborted.set)
        self.assertTrue(aborted.is_set())

    @patch('engine.vad_model')
    def test_live_draft_cadence(self, vad):
        vad.return_value.run.return_value = (np.array([1.]), None)
        for optimized, expected in [(False, 2.1), (True, 1.0)]:
            emitted = []
            track = engine.Track(lambda *args: emitted.append(args), True, optimized)
            track.feed(bytes(3*16000*4), 3)
            track.flush()
            self.assertAlmostEqual(emitted[0][2], expected, delta=512/16000)
            self.assertEqual([len(x[0]) for x in emitted if x[-1]], [3*16000//512*512])

    @patch('engine.load_engine')
    @patch('engine.vad_model')
    def test_stop_flushes_last_phrase(self, vad, load):
        vad.return_value.run.return_value = (np.array([1.]), None)
        for mode in ('standard', 'optimized'):
            with self.subTest(mode=mode):
                self.api.set_live_mode(mode)
                active = threading.Event()
                def stream(mic, stop, ready, level, attach):
                    ready()
                    yield 'Sistem', bytes(10*512*4), .32, True
                    active.set()
                    stop.wait(3)
                with patch.object(engine, 'live_audio', stream), patch.object(engine, 'decode', return_value='Son cümle'):
                    self.api.start('live', 'tr', False, False, False)
                    self.assertTrue(active.wait(2))
                    with self.assertRaises(ValueError):
                        self.api.set_live_mode('standard')
                    self.api.stop()
                    self.api._thread.join(3)
                    state = self.api.state()
                    self.assertEqual(state['status'], 'done', state)
                    self.assertEqual([r['text'] for r in state['rows']], ['Son cümle'])

    @patch('engine.load_engine')
    def test_file_uses_original_pipeline(self, load):
        self.api.set_live_mode('optimized')
        self.api._file = self.folder / 'test.wav'
        self.api._file.touch()
        def empty(*args):
            yield from ()
        with patch.object(engine, 'file_audio', empty), patch.object(engine, 'parallel_live') as parallel:
            self.api.start('file', 'tr', False, False)
            self.api._thread.join(3)
            self.assertEqual(self.api.state()['status'], 'done')
            parallel.assert_not_called()


if __name__ == '__main__':
    unittest.main()
