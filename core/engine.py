"""Local speech pipeline. Audio exists only in short in-memory buffers."""
from collections import deque
from contextlib import contextmanager
from difflib import SequenceMatcher
from functools import lru_cache
import os
import re
import threading
import numpy as np

from core import tiny_asr
from core.paths import DEFAULT_ENGINE, FRAME, RATE, ROOT, WINDOWS
from core.file_audio import file_audio

os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
if WINDOWS:
    from platforms.windows import whisper_cpp as whisper
    from platforms.windows.capture import live_audio
else:
    from platforms.macos import whisper_mlx as whisper
    from platforms.macos.capture import live_audio

release_whisper = whisper.release_whisper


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
    return dict(ready=bool(whisper.model_dir()), size=whisper.WHISPER_BYTES, name='Large v3 Turbo')


def download_model(engine, lang):
    try:
        if engine == 'tinyasr':
            tiny_asr.download(lang)
        elif not whisper.model_dir():
            whisper.download()
        if not model_info(engine, lang)['ready']:
            raise RuntimeError('Incomplete model')
    except Exception as exc:
        raise RuntimeError('Model indirilemedi. İnternet bağlantısını ve boş disk alanını kontrol edip tekrar deneyin.') from exc


def load_engine():
    location = whisper.model_dir()
    if not location:
        download_model('whisper', 'auto')
        location = whisper.model_dir()
    vad_model()
    return whisper.load(location)


@contextmanager
def inference_session(engine=DEFAULT_ENGINE, lang='tr'):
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
        whisper.clear_cache()


def decode(audio, location, lang):
    return whisper.decode(audio, location, lang)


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
