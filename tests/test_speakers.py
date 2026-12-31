import threading
import unittest
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np

import app
from core.speakers import BLOCK, LiveSpeakers, SpeakerError, Worker


class Frames:
    def __init__(self, **kwargs):
        self.i = 0

    def infer(self, raw):
        # 3 clear turns, a 1-frame glitch, then a deliberately short last block
        slots = [0]*5 + [1] + [0]*4 + [1]*7 + [0]*6
        n = (len(raw)+BLOCK-1)//BLOCK
        result = np.eye(4)[slots[self.i:self.i+n]]
        self.i += n
        return result

    def close(self):
        pass


class Recorder:
    def __init__(self, send, live):
        self.frames = []
        self.send = send

    def feed(self, raw, end, preview):
        self.frames.append(raw)

    def flush(self):
        if self.frames:
            self.send(b''.join(self.frames),0,0,True)
            self.frames.clear()


class SpeakerTests(unittest.TestCase):
    def test_continuous_turns_and_no_audio_loss(self):
        data = np.arange(22*1280+453, dtype='f').tobytes()
        found=[]
        stream = LiveSpeakers(lambda k,buf,*a: found.append((k, buf)),self.fail,Frames,Recorder)
        for i in range(0,len(data),692):
            raw=data[i:i+692]
            stream.feed(raw,(i+len(raw))/64000)
        stream.flush()
        stream.close()
        self.assertEqual([s for s,b in found],['Kişi 1','Kişi 2','Kişi 1'])
        self.assertEqual(b''.join(b for s,b in found),data)

    def test_worker_failure_preserves_pending_audio(self):
        class Failing(Frames):
            def infer(self, raw):
                if self.i>=6:
                    raise SpeakerError('test')
                return super().infer(raw)
        data = np.arange(11*1280+453, dtype='f').tobytes()
        found,errors=[],[]
        stream=LiveSpeakers(lambda k,buf,*a:found.append((k,buf)),errors.append,Failing,Recorder)
        stream.feed(data,len(data)/64000)
        stream.flush()
        stream.close()
        self.assertTrue(errors)
        self.assertEqual(found[-1][0],'Sistem')
        self.assertEqual(b''.join(b for k,b in found),data)

    @unittest.skipIf(app.WINDOWS, 'Swift helper')
    def test_cancel_while_loading(self):
        stop=threading.Event()
        stop.set()
        with patch('platforms.macos.speakers.subprocess.Popen') as spawn:
            with self.assertRaises(SpeakerError):
                Worker(cancel=stop)
            spawn.return_value.wait.assert_called_once()

    def test_microphone_only(self):
        api = self.file_api()
        raw = np.arange(22*1280+453, dtype='f').tobytes()

        def stream(source, stop, ready, level, attach):
            self.assertEqual(source, 'microphone')
            ready()
            yield 'Mikrofon', raw, len(raw)/64000, True

        def track(send, live, **kwargs):
            return Recorder(send, live)

        def fail(**kwargs):
            raise SpeakerError('Sortformer yüklenemedi.')

        with patch.object(app.audio, 'load_engine'), patch.object(app.audio, 'live_audio', stream), \
                patch.object(app.audio, 'decode', return_value='Metin'), patch.object(app.audio, 'Track', track):
            for labels, worker, expected in [(True, Frames, ['Kişi 1','Kişi 2','Kişi 1']),
                                               (False, Frames, ['Mikrofon']), (True, fail, ['Mikrofon'])]:
                with patch.object(app, 'LiveSpeakers', side_effect=lambda *a, **kw: LiveSpeakers(*a, worker=worker, **kw)):
                    api.start('live', 'tr', 'microphone', False, labels)
                    api._thread.join(3)
                    state = api.state()
                    self.assertEqual(state['status'], 'done', state)
                    self.assertEqual([row['src'] for row in state['rows']], expected)
                    if worker == fail:
                        self.assertIn('Mikrofon', state['warning'])
            with self.assertRaises(ValueError):
                api.start('live', 'tr', 'bad', False)

    def test_opt_out(self):
        with patch.object(app.audio,'load_engine'), patch.object(app.audio,'live_audio',return_value=iter_empty()), patch.object(app,'LiveSpeakers') as sp:
            folder = TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            api = app.Bridge(Path(folder.name))
            api.set_engine('whisper')
            api.start('live','tr',False,False,False)
            api._thread.join(3)
            self.assertEqual(api.state()['status'],'done')
            sp.assert_not_called()

    def file_api(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        api = app.Bridge(Path(folder.name))
        api.set_engine('whisper')
        api._file = Path(folder.name) / 'test.wav'
        api._file.touch()
        return api

    def test_file_labeling_uses_selected_engine_and_file_tracks(self):
        raw = np.arange(22*1280+453, dtype='f').tobytes()
        def stream(path, stop, ready, attach):
            ready(len(raw)/64000)
            for i in range(0, len(raw), 65536):
                buf = raw[i:i+65536]
                yield 'Dosya', buf, (i+len(buf))/64000, False

        def make_track(send, live):
            self.assertFalse(live)
            return Recorder(send, live)

        for name in ('whisper', 'tinyasr'):
            api = self.file_api()
            api.set_engine(name)
            with self.subTest(engine=name), patch.object(app.audio, 'inference_session') as session, \
                    patch.object(app.audio, 'decode', return_value='Whisper') as whisper, \
                    patch.object(app.audio, 'Track', side_effect=make_track), \
                    patch.object(app.audio, 'file_audio', stream), \
                    patch.object(app, 'LiveSpeakers', side_effect=lambda *a, **kw: LiveSpeakers(*a, worker=Frames, **kw)):
                model = session.return_value.__enter__.return_value
                model.decode.return_value = 'TinyASR'
                api.start('file', 'tr', False, True, True)
                api._thread.join(3)
                session.assert_called_once_with(name, 'tr')
                state = api.state()
                self.assertEqual(state['status'], 'done', state)
                self.assertEqual(state['seconds'], state['total'])
                self.assertEqual([r['src'] for r in state['rows']], ['Kişi 1','Kişi 2','Kişi 1'])
                self.assertEqual([r['text'].lower() for r in state['rows']], [name]*3)
                self.assertFalse(any(r.get('draft') for r in state['rows']))
                active, inactive = (whisper, model.decode) if name == 'whisper' else (model.decode, whisper)
                inactive.assert_not_called()
                self.assertEqual(b''.join(c.args[0] for c in active.call_args_list), raw)
                saved, = api.history()
                self.assertEqual(api.read(saved['id'])['rows'], state['rows'])
                self.assertIn('Kişi 2', api._content(saved['id'], 'srt'))

    @patch('app.LiveSpeakers')
    @patch('core.engine.load_engine')
    def test_file_default_and_explicit_opt_out(self, load, labels):
        api = self.file_api()
        with patch.object(app.audio, 'file_audio', side_effect=lambda *a: iter_empty()):
            for args in ((), (False,)):
                api.start('file', 'tr', False, False, *args)
                api._thread.join(3)
                self.assertEqual(api.state()['status'], 'done')
        labels.assert_not_called()

    def test_file_fallback_uses_file_label_and_localized_warning(self):
        api = self.file_api()
        fail = Mock(side_effect=SpeakerError('Sortformer yüklenemedi.'))
        def stream(*args):
            yield 'Dosya', bytes(BLOCK), .08, False
        with patch.object(app.audio, 'load_engine'), patch.object(app.audio, 'file_audio', stream), \
                patch.object(app.audio, 'decode', return_value='Metin'), patch.object(app.audio, 'Track', Recorder), \
                patch.object(app, 'LiveSpeakers', side_effect=lambda *a, **kw: LiveSpeakers(*a, worker=fail, **kw)):
            api.start('file', 'tr', False, False, True)
            api._thread.join(3)
        state = api.state()
        self.assertEqual(state['status'], 'done')
        self.assertEqual(state['rows'][0]['src'], 'Dosya')
        self.assertIn('kişi ayrımı olmadan', state['warning'])
        api.set_ui_language('en')
        self.assertIn('without speaker labels', api.state()['warning'])

    def test_cancel_during_file_labeling_closes_worker_without_saving(self):
        api = self.file_api()
        started = threading.Event()
        def stream(path, stop, ready, attach):
            yield 'Dosya', bytes(BLOCK), .08, False
            started.set()
            stop.wait(3)
        with patch.object(app.audio, 'load_engine'), patch.object(app.audio, 'file_audio', stream), \
                patch.object(app, 'LiveSpeakers') as labels:
            api.start('file', 'tr', False, True, True)
            self.assertTrue(started.wait(2))
            api.stop()
            api._thread.join(3)
        labels.return_value.close.assert_called_once()
        labels.return_value.flush.assert_not_called()
        self.assertEqual(api.state()['status'], 'cancelled')
        self.assertEqual(api.history(), [])

    def test_export(self):
        rows = [dict(src=src,start=i,end=i+1,text='Merhaba') for i,src in enumerate(('Kişi 2','Sen'))]
        for fmt in ('srt','txt'):
            self.assertIn('Kişi 2 · Merhaba',app.render(rows,fmt))
            self.assertIn('Sen · Merhaba',app.render(rows,fmt))


def iter_empty():
    yield from ()


if __name__=='__main__':
    unittest.main()
