"""Local speech pipeline. Audio exists only in short in-memory buffers."""
from collections import deque
from contextlib import contextmanager
from difflib import SequenceMatcher
from pathlib import Path
from functools import lru_cache
import os
import queue
import re
import struct
import subprocess
import sys
import threading
import numpy as np
import tiny_asr

ROOT = Path(__file__).resolve().parent
CAPTURE = ROOT / 'DuyumCapture' if getattr(sys, 'frozen', False) else ROOT / 'work/DuyumCapture'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
MODEL = 'mlx-community/whisper-large-v3-turbo'
WHISPER_BYTES = 1_613_977_612
RATE = 16000
FRAME = 512
# Only unused MLX buffers. Leave model weights and working memory unrestricted.
MLX_CACHE_LIMIT = 512 * 1024**2

def model_dir():
    cache = Path(os.getenv('HF_HUB_CACHE', Path(os.getenv('HF_HOME', Path.home()/'.cache/huggingface'))/'hub'))
    snapshots = cache / ('models--' + MODEL.replace('/', '--')) / 'snapshots'
    for path in sorted(snapshots.glob('*')):
        if (path/'config.json').is_file() and (path/'weights.safetensors').is_file():
            return str(path)
    return None

@lru_cache
def vad_model():
    import onnxruntime as ort
    cfg = ort.SessionOptions()
    cfg.intra_op_num_threads = cfg.inter_op_num_threads = 1
    return ort.InferenceSession(str(ROOT/'vad.onnx'), cfg, providers=['CPUExecutionProvider'])

def model_info(engine, lang):
    if engine == 'tinyasr':
        missing = sum(tiny_asr.FILES[name][0] for name in tiny_asr.files(lang)
                      if not tiny_asr.cached(name))
        return dict(ready=not missing, size=missing, name=tiny_asr.PACKS[lang].upper())
    return dict(ready=bool(model_dir()), size=WHISPER_BYTES, name='Large v3 Turbo')


def download_model(engine, lang):
    try:
        if engine == 'tinyasr':
            tiny_asr.download(lang)
        elif not model_dir():
            from huggingface_hub import snapshot_download
            snapshot_download(MODEL, allow_patterns=['config.json', 'weights.safetensors'], token=False)
        if not model_info(engine, lang)['ready']:
            raise RuntimeError('Incomplete model')
    except Exception as exc:
        raise RuntimeError('Model indirilemedi. İnternet bağlantısını ve boş disk alanını kontrol edip tekrar deneyin.') from exc


def release_whisper():
    module = sys.modules.get('mlx_whisper.transcribe')
    if module is not None:
        module.ModelHolder.model = None
        module.ModelHolder.model_path = None
        sys.modules['mlx.core'].clear_cache()


def load_engine():
    import mlx.core as mx
    from mlx_whisper.transcribe import ModelHolder
    mx.set_cache_limit(MLX_CACHE_LIMIT)
    location = model_dir()
    if not location:
        download_model('whisper', 'auto')
        location = model_dir()
    ModelHolder.get_model(location, mx.float16)
    vad_model()
    return location

@contextmanager
def inference_session(engine='whisper', lang='tr'):
    if engine == 'tinyasr':
        release_whisper()
        if not model_info(engine, lang)['ready']:
            download_model(engine, lang)
        vad_model()
        model = tiny_asr.Recognizer(lang)
        try:
            yield model
        finally:
            model.close()
        return
    try:
        yield load_engine()
    finally:
        # The decoder has finished. Keep the model loaded, release unused buffers.
        mx = sys.modules.get('mlx.core')
        if mx is not None:
            mx.clear_cache()

def decode(audio, location, lang):
    from mlx_whisper import transcribe
    result = transcribe(audio, path_or_hf_repo=location, language=None if lang == 'auto' else lang,
                        temperature=0., condition_on_previous_text=False, verbose=None)
    return ' '.join(s['text'].strip() for s in result['segments']
                    if s.get('compression_ratio', 0) < 2.7 and s.get('avg_logprob', 0) > -1.35).strip()

# Match words across consecutive windows even when punctuation and casing change.
# Split Han and kana separately because they need not have spaces between words.
_WORD = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]|[^\W_\u3040-\u30ff\u3400-\u9fff]+')


def _join_preview(previous, tail):
    """Keep the old prefix only if the overlapping audio has an unambiguous anchor."""
    old = list(_WORD.finditer(previous))[-32:]
    new = list(_WORD.finditer(tail))
    def keys(words):
        return [m.group().casefold().replace('i\u0307', 'i') for m in words]

    left, right = keys(old), keys(new)
    i, j, size = SequenceMatcher(None, left, right, autojunk=False).find_longest_match()
    if size < 2:
        return None
    anchor = left[i:i+size]
    for tokens in (left, right):
        if sum(tokens[k:k+size] == anchor for k in range(len(tokens)-size+1)) != 1:
            return None
    # Join inside the match, away from the possibly truncated first/last words.
    mid = size // 2
    return previous[:old[i+mid].start()] + tail[new[j+mid].start():]


class WhisperPreviews:
    """Per-source draft context for one live session. Finals always use the full audio."""
    WINDOW = 6 * RATE
    OVERLAP = 3 * RATE

    def __init__(self):
        self.drafts = {}

    def decode(self, audio, location, lang, src, start, final):
        previous = self.drafts.pop(src, None)
        if final:
            return decode(audio, location, lang)
        if (previous and previous[0] == start and len(audio) > self.WINDOW
                and 0 < len(audio) - previous[1] <= self.WINDOW - self.OVERLAP):
            tail = decode(audio[-self.WINDOW:], location, lang)
            text = _join_preview(previous[2], tail)
            if not text:
                # Keep the last visible draft. Rebuild from the full buffer next time.
                return ''
        else:
            text = decode(audio, location, lang)
        if text:
            self.drafts[src] = (start, len(audio), text)
        return text


class Track:
    """One recurrent Silero state per source. Replace previews until a pause commits text."""
    def __init__(self, send, live, optimized=False):
        self.optimized = optimized
        self.preview_interval = 1.0 if optimized else 2.1
        self.send, self.live = send, live
        self.state = np.zeros((2, 1, 128), np.float32)
        self.ctx = np.zeros(64, np.float32)
        self.frames = []
        self.pre = deque(maxlen=8)
        self.rest = b''
        self.quiet = self.voiced = 0
        self.start = self.last = self.end = 0.

    def feed(self, raw, end, preview=True):
        raw = self.rest + raw
        count = len(raw) // (4 * FRAME)
        self.rest = raw[count * 4 * FRAME:]
        samples = np.frombuffer(raw, '<f4')
        t = end - len(samples)/RATE
        for i in range(count):
            x = samples[i*FRAME:(i+1)*FRAME]
            t += FRAME/RATE
            data = np.concatenate((self.ctx, x))[None,:]
            prob, self.state = vad_model().run(None, {'input':data, 'state':self.state, 'sr':np.array(RATE, np.int64)})
            self.ctx = x[-64:].copy()
            voice = prob.item() > (.33 if self.frames else .52)
            if not self.frames:
                self.pre.append(x.copy())
                if not voice:
                    continue
                self.frames = list(self.pre)
                self.pre.clear()
                self.start = max(0, t-len(self.frames)*FRAME/RATE)
                self.last = self.start
            else:
                self.frames.append(x.copy())
            self.end = t
            self.voiced += int(voice)
            self.quiet = 0 if voice else self.quiet + 1
            n = len(self.frames)
            if self.quiet >= (19 if self.live else 32) or (n > 350 and self.quiet >= 5) or n >= 715:
                self.flush()
            elif (self.live and preview and self.voiced >= 7 and t-self.last >= self.preview_interval
                  and (not self.optimized or self.quiet < 5)):  # Suppress drafts after 160 ms of silence.
                self.send(np.concatenate(self.frames), self.start, self.end, False)
                self.last = t

    def flush(self):
        if self.voiced >= 5:
            self.send(np.concatenate(self.frames), self.start, self.end, True)
        self.frames.clear()
        self.voiced = self.quiet = 0

def parallel_live(produce, decode, abort):
    """Process incoming speech while recognition runs on its model-loading thread."""
    condition = threading.Condition()
    finals, drafts = deque(), {}
    done = cancelled = False
    failure = None

    def enqueue(src, samples, start, end, final):
        item = (src, samples, start, end, final)
        with condition:
            # A newer preview or a final supersedes a queued preview for this source.
            drafts.pop(src, None)
            if final:
                condition.wait_for(lambda: cancelled or len(finals) < 8)
            if cancelled:
                return
            if final:
                finals.append(item)
            else:
                drafts[src] = item
            condition.notify_all()

    def run():
        nonlocal done, failure
        try:
            produce(enqueue)
        except Exception as exc:
            failure = exc
        finally:
            with condition:
                done = True
                drafts.clear()
                condition.notify_all()

    worker = threading.Thread(target=run, name='Duyum-LiveAudio', daemon=True)
    worker.start()
    try:
        while True:
            with condition:
                condition.wait_for(lambda: finals or drafts or done)
                if finals:
                    item = finals.popleft()
                    condition.notify_all()
                elif drafts:
                    item = drafts.pop(next(iter(drafts)))
                else:
                    break
            decode(*item)
    except BaseException:
        with condition:
            cancelled = True
            condition.notify_all()
        abort()
        raise
    finally:
        worker.join()
    if failure:
        raise failure


def file_audio(path, stop, ready, attach):
    # DuyumCapture writes a Float64 duration followed by mono Float32 samples.
    cmd = [str(CAPTURE), '--file', str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as proc:
        attach(proc)
        # Drain framework diagnostics while PCM flows, keeping only the final message.
        errors = deque(maxlen=1)
        reader = threading.Thread(target=errors.extend, args=(proc.stderr,), daemon=True)
        reader.start()
        n = 0
        try:
            header = proc.stdout.read(8)
            if len(header) == 8 and not stop.is_set():
                ready(struct.unpack('<d', header)[0])
                while not stop.is_set():
                    raw = proc.stdout.read(4*FRAME*32)
                    if not raw or stop.is_set():
                        break
                    if len(raw) % 4:
                        raise RuntimeError('Dosya okunurken ses akışı kesildi.')
                    n += len(raw)//4
                    yield 'Dosya', raw, n/RATE, False
            if not stop.is_set() and (proc.wait() or not n):
                reader.join()
                if errors and proc.returncode == 1:
                    raise RuntimeError(errors[-1].decode(errors='replace').strip())
                raise RuntimeError('Dosyada okunabilir bir ses parçası bulunamadı.')
        finally:
            if proc.poll() is None:
                proc.kill()
            reader.join()
            attach(None)

def packets(proc, stop, ready, level, out):
    first = None
    try:
        while not stop.is_set():
            header = proc.stdout.read(16)
            if len(header) != 16:
                if stop.is_set():
                    break
                raise RuntimeError(proc.stderr.read().decode(errors='replace')[:600] or 'Ses bağlantısı kesildi.')
            src, n, ms = struct.unpack('<IIQ', header)
            if n == 0:
                ready()
                continue
            if n > RATE * 3 or src > 1:
                raise RuntimeError('Geçersiz ses paketi.')
            buf = proc.stdout.read(4*n)
            if len(buf) != 4*n:
                if stop.is_set():
                    break
                raise RuntimeError('Ses bağlantısı kesildi.')
            if first is None:
                first = ms - round(n*1000/RATE)
                ready()
            level(buf)
            out.put_nowait(('Mikrofon' if src else 'Sistem', buf, (ms-first)/1000))
    except queue.Full:
        out.put(RuntimeError('Ses işleme kuyruğu doldu. Diğer yoğun uygulamaları kapatıp tekrar deneyin.'))
    except Exception as e:
        out.put(e)
    finally:
        out.put(None)

def live_audio(mic, stop, ready, level, attach):
    out = queue.Queue(6000)
    with subprocess.Popen([str(CAPTURE)] + (['--mic'] if mic else []),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        attach(proc)
        reader = threading.Thread(target=packets, args=(proc, stop, ready, level, out), daemon=True)
        reader.start()
        try:
            while True:
                if stop.is_set() and proc.poll() is None:
                    proc.terminate()
                try:
                    packet = out.get(timeout=.1)
                except queue.Empty:
                    continue
                if packet is None:
                    break
                if isinstance(packet, Exception):
                    raise packet
                yield *packet, out.qsize() < 65 and not stop.is_set()
        finally:
            if proc.poll() is None:
                proc.kill()
            reader.join(timeout=1)
            attach(None)
