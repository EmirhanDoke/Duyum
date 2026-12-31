"""Integration check with the pinned single-speaker fixture from the Windows CI workflow."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from app import Bridge


def verify(path):
    with TemporaryDirectory() as folder:
        api = Bridge(Path(folder))
        api._file = path.resolve()
        for name in ('tinyasr', 'whisper'):
            api.set_engine(name)
            api.start('file', 'en', False, True, True)
            api._thread.join(timeout=360)
            state = api.state()
            assert state['status'] == 'done' and not state['warning'], state
            assert 'country' in api._content(None, 'txt').lower(), state
            assert {row['src'] for row in state['rows']} == {'Kişi 1'}, state
            saved, = api.history()
            assert api.read(saved['id'])['rows'] == state['rows']
            api.remove(saved['id'])
            print(name, len(state['rows']), 'segments')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
