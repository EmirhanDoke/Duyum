"""Exercise both live modes without recording audio or loading MLX."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np

import app
from core import engine


class ModeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.api = app.Bridge(self.folder)

        self.api.set_engine('whisper')

    @unittest.skipIf(app.WINDOWS, 'MLX')
    def test_release_cache_on_exit_and_failure(self):
        mx = Mock()
        with patch.dict('sys.modules', {'mlx.core': mx}), patch.object(engine, 'load_engine'):
            with engine.inference_session('whisper'):
                mx.clear_cache.assert_not_called()
            mx.clear_cache.assert_called_once()
            mx.clear_cache.reset_mock()
            with self.assertRaisesRegex(RuntimeError, 'decode'):
                with engine.inference_session('whisper'):
                    raise RuntimeError('decode')
            mx.clear_cache.assert_called_once()

    def test_persistence_and_validation(self):
        self.assertEqual(self.api._live_mode(), 'optimized')
        for mode in ('optimized', 'standard'):
            self.api.set_live_mode(mode)
            self.assertEqual(app.Bridge(self.folder)._live_mode(), mode)
            self.assertEqual(self.api.history(), [])
        with self.assertRaises(ValueError):
            self.api.set_live_mode('bad')
        (self.folder / '.live-mode').write_bytes(b'\xff')
        self.assertEqual(self.api._live_mode(), 'optimized')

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

    @patch('core.engine.vad_model')
    def test_live_draft_cadence(self, vad):
        vad.return_value.run.return_value = (np.array([1.]), None)
        for optimized, expected in [(False, 2.1), (True, 1.0)]:
            emitted = []
            track = engine.Track(lambda *args: emitted.append(args), True, optimized)
            track.feed(bytes(3*16000*4), 3)
            track.flush()
            self.assertAlmostEqual(emitted[0][2], expected, delta=512/16000)
            self.assertEqual([len(x[0]) for x in emitted if x[-1]], [3*16000//512*512])

    @patch('core.engine.vad_model')
    def test_silence_skips_draft_but_keeps_audio_and_resumes(self, vad):
        for voiced, expect_first in [(27, False), (28, True)]:
            # The first preview falls on frame 32, after 5 or 4 quiet frames.
            probabilities = [1]*voiced + [0]*(32-voiced) + [1]*3 + [0]*19
            vad.return_value.run.side_effect = [(np.array([p]), None) for p in probabilities]
            events = []
            track = engine.Track(lambda *args: events.append(args), True, True)
            track.feed(bytes(32*512*4), 1.024)
            self.assertEqual(bool(events), expect_first)
            track.feed(bytes(22*512*4), 54*.032)
            self.assertEqual([len(x[0])//512 for x in events], [32 if expect_first else 33, 54])
            self.assertEqual([x[-1] for x in events], [False, True])

    @patch('core.engine.vad_model')
    def test_standard_mode_still_previews_in_silence(self, vad):
        vad.return_value.run.side_effect = [(np.array([p]), None) for p in [1]*61+[0]*5]
        send = Mock()
        engine.Track(send, True).feed(bytes(66*512*4), 66*.032)
        send.assert_called_once()

    @patch('core.engine.decode')
    def test_sliding_draft_is_per_source_and_never_used_for_final(self, decode):
        previews = engine.WhisperPreviews()
        pcm = np.arange(9*engine.RATE, dtype=np.float32)
        def run(seconds, src='Sistem', final=False):
            return previews.decode(pcm[:seconds*engine.RATE], 'model', 'tr', src, 0, final)
        decode.side_effect = ['Bugün yeni bir proje...', 'Senin cümlen',
                              'Yeni bir proje başlıyor.', 'Kesin metin']
        run(5)
        run(7, 'Sen')
        self.assertEqual(len(decode.call_args.args[0]), 7*engine.RATE)
        self.assertEqual(run(7), 'Bugün yeni bir proje başlıyor.')
        np.testing.assert_array_equal(decode.call_args.args[0], pcm[engine.RATE:7*engine.RATE])
        self.assertEqual(run(9, final=True), 'Kesin metin')
        np.testing.assert_array_equal(decode.call_args.args[0], pcm)
        self.assertEqual(list(previews.drafts), ['Sen'])

    @patch('core.engine.decode')
    def test_draft_recovery_after_ambiguous_or_missed_updates(self, decode):
        previews = engine.WhisperPreviews()
        decode.side_effect = ['bir iki bir iki', 'bir iki üç', 'yenilendi', 'gecikti', 'yeni']
        def run(seconds, start=0):
            return previews.decode(np.zeros(seconds*engine.RATE), 'model', 'tr', 'Sen', start, False)
        self.assertEqual(run(6), 'bir iki bir iki')
        self.assertEqual(run(7), '')
        self.assertEqual(run(8), 'yenilendi')
        self.assertEqual(run(12), 'gecikti')
        self.assertEqual(run(13, start=20), 'yeni')
        self.assertEqual([len(c.args[0])//engine.RATE for c in decode.call_args_list], [6,6,8,12,13])
        self.assertEqual(engine._join_preview('我们今天', '今天见面'), '我们今天见面')

    def test_transcript_deltas_preserve_late_arrivals_and_draft_removals(self):
        api = self.api
        rev = api.state()['rev']
        system = dict(src='Sistem', start=3, end=4, text='Merhaba')
        mic = dict(src='Sen', start=1, end=5, text='Selam')
        api._publish(mic, False)
        api._publish(system, True)
        update = api.state(rev)
        self.assertNotIn('rows', update)
        self.assertEqual(update['inserts'], [(0, system)])
        self.assertEqual(update['drafts'], [dict(mic, draft=True)])
        api._publish(mic, True)
        self.assertEqual(api.state(rev)['inserts'], [(0, system), (0, mic)])
        self.assertEqual(api.state()['rows'], [mic, system])
        api._publish(system, False)
        rev = api.state()['rev']
        api._publish(dict(system, text=''), True)
        delta = api.state(rev)
        self.assertEqual(delta['drafts'], [])
        self.assertEqual(delta['inserts'], [])
        unchanged = api.state(delta['rev'])
        self.assertTrue({'rows','inserts','drafts'}.isdisjoint(unchanged))

    def test_long_transcript_bounded_updates_and_full_recovery(self):
        api = self.api
        for n in range(5000):
            api._publish(dict(src='Sen', start=n, end=n+1, text=str(n)), True)
        self.assertEqual(len(api._inserts), 256)
        self.assertEqual(len(api.state(0)['rows']), 5000)
        self.assertEqual(len(api.state(5000-256)['inserts']), 256)
        update = api.state(4999)
        self.assertNotIn('rows', update)
        self.assertEqual(update['inserts'], [(4999, api._rows[-1])])

    @patch('core.engine.load_engine')
    @patch('core.engine.vad_model')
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

    @patch('core.engine.load_engine')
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
