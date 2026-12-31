import threading
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np

import app
from speakers import BLOCK, LiveSpeakers, SpeakerError, Worker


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

    def test_cancel_while_loading(self):
        stop=threading.Event()
        stop.set()
        with patch('speakers.subprocess.Popen') as spawn:
            with self.assertRaises(SpeakerError):
                Worker(cancel=stop)
            spawn.return_value.wait.assert_called_once()

    def test_opt_out(self):
        with patch.object(app.audio,'load_engine'), patch.object(app.audio,'live_audio',return_value=iter_empty()), patch.object(app,'LiveSpeakers') as sp:
            folder = TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            api = app.Bridge(Path(folder.name))
            api.start('live','tr',False,False,False)
            api._thread.join(3)
            self.assertEqual(api.state()['status'],'done')
            sp.assert_not_called()

    def test_export(self):
        rows = [dict(src=src,start=i,end=i+1,text='Merhaba') for i,src in enumerate(('Kişi 2','Sen'))]
        for fmt in ('srt','txt'):
            self.assertIn('Kişi 2 · Merhaba',app.render(rows,fmt))
            self.assertIn('Sen · Merhaba',app.render(rows,fmt))


def iter_empty():
    yield from ()


if __name__=='__main__':
    unittest.main()
