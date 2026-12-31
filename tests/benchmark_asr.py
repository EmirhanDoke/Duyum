"""Run one engine in a fresh process. Input is a WAV and a plain reference transcript."""
import json
import sys
import re
import time
import threading
import unicodedata
import wave
from tempfile import TemporaryDirectory
from pathlib import Path
from app import Bridge, _memory_bytes


def words(text):
    text = unicodedata.normalize('NFC', text).replace('İ', 'i').replace('I', 'ı').lower()
    return re.findall(r'[^\W_]+', re.sub(r"['’]", '', text))


def errors(ref, hyp):
    prev = list(range(len(hyp)+1))
    for i, a in enumerate(ref, 1):
        row = [i]
        for j, b in enumerate(hyp, 1):
            row.append(min(prev[j]+1, row[-1]+1, prev[j-1]+(a != b)))
        prev = row
    return prev[-1]


def measure(engine, path, reference):
    ref = words(Path(reference).read_text())
    if not ref:
        raise ValueError('A reference transcript is required')
    with wave.open(path) as wav:
        duration = wav.getnframes() / wav.getframerate()
    with TemporaryDirectory() as folder:
        api = Bridge(Path(folder))
        api.set_engine(engine)
        api._file = Path(path)
        assert api.model_info('tr')['ready'], 'Download the model in Settings before benchmarking'
        samples = [_memory_bytes()]
        stop = threading.Event()
        def monitor():
            while not stop.wait(.025):
                samples.append(_memory_bytes())
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        start = time.perf_counter()
        api.start('file', 'tr', False, False)
        api._thread.join()
        elapsed = time.perf_counter() - start
        stop.set()
        thread.join()
        state = api.state()
        assert state['status'] == 'done', state['error']
        text = ' '.join(row['text'] for row in state['rows'])
        n = errors(ref, words(text))
        return dict(engine=engine, seconds=round(elapsed,3), duration=duration,
                    peak_MB=round(max(samples)/1e6), base_MB=round(samples[0]/1e6),
                    errors=n, words=len(ref), WER=round(100*n/len(ref),2), rows=len(state['rows']))

if __name__ == '__main__':
    print(json.dumps(measure(*sys.argv[1:])))
