"""Run the actual MLX/Sortformer pipeline using a synthetic stream and no capture permissions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
import app
import speakers
from test_stream_model import fixture


def audio_stream(mic,stop,ready,level,attach):
    ready()
    n = 0
    for raw in fixture():
        for i in range(0,len(raw),640):
            buf = raw[i:i+640]
            n += len(buf)
            yield 'Sistem',buf,n/64000,True
    if mic:
        for raw in [next(fixture())]:
            for i in range(0,len(raw),640):
                buf=raw[i:i+640]
                n+=len(buf)
                yield 'Mikrofon',buf,n/64000,True


if __name__ == '__main__':
    if len(sys.argv)>1:
        base=Path(sys.argv[1]).resolve()/'Contents/Frameworks'
        speakers.HELPER=base/'DuyumSpeakers'
        speakers.MODEL=base/'models'/speakers.MODEL.name
    with TemporaryDirectory() as folder, patch.object(app.audio,'live_audio',audio_stream):
        api=app.Bridge(Path(folder))
        api.start('live','en',True,True,True)
        api._thread.join(180)
        state=api.state()
        assert state['status']=='done' and not state['warning'],state
        print(app.render(state['rows'],'txt'),flush=True)
        assert [r['src'] for r in state['rows']]==['Kişi 1','Kişi 2','Kişi 1','Sen']
        assert [p.suffix for p in Path(folder).iterdir()]==['.json']
        saved=api.history()[0]
        assert api.read(saved['id'])['rows']==state['rows']
        assert 'Kişi 2' in api._content(saved['id'],'srt')
        assert 'Sen' in api._content(saved['id'],'txt')
        api.remove(saved['id'])
