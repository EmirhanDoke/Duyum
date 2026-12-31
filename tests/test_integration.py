"""Run the actual MLX/Sortformer pipeline using a synthetic stream and no capture permissions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
import app
from platforms.macos import speakers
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
    for mode in ('standard', 'optimized'):
        print('Mode', mode, flush=True)
        with TemporaryDirectory() as folder, patch.object(app.audio,'live_audio',audio_stream):
            api=app.Bridge(Path(folder))
            if mode == 'optimized':
                api.set_live_mode(mode)
            api.start('live','en',True,True,True)
            api._thread.join(180)
            state=api.state()
            assert state['status']=='done' and not state['warning'],state
            import mlx.core as mx
            assert mx.get_cache_memory() == 0, 'Unused MLX buffers remained after stop'
            assert mx.set_cache_limit(app.audio.whisper.MLX_CACHE_LIMIT) == app.audio.whisper.MLX_CACHE_LIMIT
            print(app.render(state['rows'],'txt'),flush=True)
            assert [r['src'] for r in state['rows']]==['Kişi 1','Kişi 2','Kişi 1','Sen']
            saved, = api.history()
            files = {saved['id']+'.json'}
            if mode == 'optimized':
                files.add('.live-mode')
            assert {p.name for p in Path(folder).iterdir()} == files
            assert api.read(saved['id'])['rows']==state['rows']
            assert 'Kişi 2' in api._content(saved['id'],'srt')
            assert 'Sen' in api._content(saved['id'],'txt')
            api.remove(saved['id'])
