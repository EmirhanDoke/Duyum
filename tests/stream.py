"""Use the captured-packet fixture from Sample.swift. No system capture permission required."""
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import queue
import threading
from platforms.macos.capture import packets
from core.engine import Track, load_engine, decode

data = Path(sys.argv[1]).read_bytes()
out = queue.Queue()
packets(SimpleNamespace(stdout=io.BytesIO(data),stderr=io.BytesIO()),threading.Event(),lambda:None,lambda _:None,out)
model = load_engine()
final = []
def send(samples, start, end, done):
    text = decode(samples, model, 'tr')
    print(round(start,2),round(end,2),'final' if done else 'draft',text)
    if done:
        final.append(text)
track = Track(send,True)
while True:
    item = out.get()
    if isinstance(item, RuntimeError): # EOF of the fixture
        assert str(item)=='Ses bağlantısı kesildi.'
        break
    src, raw, end = item
    assert src=='Sistem'
    track.feed(raw,end)
track.flush()
assert 'projemizi' in ' '.join(final)
