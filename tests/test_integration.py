"""Run the actual MLX/Sortformer pipeline using a synthetic stream and no capture permissions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
import app
from platforms.macos import speakers
from test_stream_model import fixture


def audio_stream(source,stop,ready,level,attach):
    ready()
    n = 0
    for raw in fixture():
        for i in range(0,len(raw),640):
            buf = raw[i:i+640]
            n += len(buf)
            yield 'Sistem',buf,n/64000,True
    if source == 'both':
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
            api.set_engine('whisper')
            if mode == 'standard':
                api.set_live_mode(mode)
            # Measure at the actual clear. Thread teardown can cache a few scalar
            # buffers again after the session has released its working memory.
            cleared = []
            clear_cache = app.audio.whisper.clear_cache

            def measure_clear():
                import mlx.core as mx
                clear_cache()
                cleared.append(mx.get_cache_memory())

            with patch.object(app.audio.whisper, 'clear_cache', measure_clear):
                api.start('live','en','both',True,True)
                api._thread.join(180)
            state=api.state()
            assert state['status']=='done' and not state['warning'],state
            import mlx.core as mx
            assert cleared == [0], cleared
            remaining = mx.get_cache_memory()
            assert remaining < 4096, f'{remaining} cached bytes after thread exit'
            assert mx.set_cache_limit(app.audio.whisper.MLX_CACHE_LIMIT) == app.audio.whisper.MLX_CACHE_LIMIT
            print(app.render(state['rows'],'txt'),flush=True)
            assert [r['src'] for r in state['rows']]==['Kişi 1','Kişi 2','Kişi 1','Sen']
            saved, = api.history()
            files = {saved['id']+'.json', '.engine'}
            if mode == 'standard':
                files.add('.live-mode')
            assert {p.name for p in Path(folder).iterdir()} == files
            assert api.read(saved['id'])['rows']==state['rows']
            assert 'Kişi 2' in api._content(saved['id'],'srt')
            assert 'Sen' in api._content(saved['id'],'txt')
            api.remove(saved['id'])
