"""TinyASR v10 C API. Language packs are fetched on demand, never by the build."""
import ctypes as C
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

LIBRARY = Path(__file__).resolve().parent / ('libtinyasr.dylib' if getattr(sys, 'frozen', False)
                                             else 'work/libtinyasr.dylib')
REPO = 'TelegramMessenger/TinyASR'
REVISION = '0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239'
PACKS = {
    'tr': 'tr-az', 'en': 'en-es-it-pt', 'es': 'en-es-it-pt', 'it': 'en-es-it-pt',
    'fr': 'fr-de', 'de': 'fr-de', 'ru': 'en-ru-uk', 'ar': 'ar',
    'nl': 'nl-sv-no-da-is-af', 'ja': 'ja', 'zh': 'zh',
}
VAD = 'silero_vad.onnx.gz'
FILES = {
    'tr-az.tzf.gz': (31313496, '8c24de3262e4615cb0734a32be7ebf9e48eaddf60d9a9bfd4f95d16bb0691a78'),
    'en-es-it-pt.tzf.gz': (32201841, '7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20'),
    'en-ru-uk.tzf.gz': (33400935, '5215d4e6c90b9c119f1267862d83833ba5b6ea9c28c5df4ebefe4265e26f2f53'),
    'fr-de.tzf.gz': (32274593, 'bad824503ae2250abab9004e36e863746e540209e01200a2294314e185a6b226'),
    'ar.tzf.gz': (31288180, 'ab77dcb6a17fd2b4b0d0ecf1534f6b1147ab28dbabcd6e5a4c4340bdd5eeb4e3'),
    'nl-sv-no-da-is-af.tzf.gz': (38278216, 'f3953e13b986071c11fc333ae6d9ca973fc0a67e9364fb5203e4ac7082e8d234'),
    'ja.tzf.gz': (38764152, 'a45ae9ceefd835f445129186d305162ee40a2c7603b2c8bd762e4a51cbb303d7'),
    'zh.tzf.gz': (37248428, '533cd1ccf30fc6f4e0308dfa81f80f0323bacc51a927c1850a24e7a8e176bb59'),
    VAD: (1936861, '4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13'),
}


def files(lang):
    return (PACKS[lang] + '.tzf.gz', VAD)


@lru_cache(maxsize=32)
def _verified(path, modified, digest):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() == digest


def cached(name):
    from huggingface_hub import try_to_load_from_cache
    found = try_to_load_from_cache(REPO, 'models/' + name, revision=REVISION)
    if isinstance(found, str):
        path = Path(found)
        size, digest = FILES[name]
        try:
            info = path.stat()
            if info.st_size == size and _verified(path, info.st_mtime_ns, digest):
                return path
        except FileNotFoundError:
            return None
    return None


def download(lang):
    from huggingface_hub import hf_hub_download, try_to_load_from_cache
    for name in files(lang):
        if cached(name):
            continue
        key = 'models/' + name
        corrupt = isinstance(try_to_load_from_cache(REPO, key, revision=REVISION), str)
        hf_hub_download(REPO, key, revision=REVISION, force_download=corrupt, token=False)
        if not cached(name):
            raise RuntimeError('TinyASR model verification failed.')


@lru_cache(maxsize=1)
def library():
    lib = C.CDLL(str(LIBRARY))
    ptr, size, string, uint = C.c_void_p, C.c_size_t, C.c_char_p, C.c_uint32

    def bind(name, result, *args):
        fn = getattr(lib, 'tinyasr_' + name)
        fn.argtypes, fn.restype = args, result

    bind('version', uint)
    if lib.tinyasr_version() != 10:
        raise RuntimeError('Incompatible TinyASR library.')
    bind('load', ptr, string, size, string, size, string, size)
    bind('set_threads', None, ptr, uint)
    bind('free', None, ptr)
    bind('session_new', ptr, ptr, string, ptr, uint, C.c_int, string, size)
    bind('session_push', string, ptr, ptr, size)
    bind('session_free', None, ptr)
    bind('file_new', ptr, ptr, string, uint, string, size)
    bind('file_push', None, ptr, ptr, size)
    bind('file_next', string, ptr)
    bind('file_finish', None, ptr)
    bind('file_free', None, ptr)
    return lib


class Recognizer:
    """Track snapshots grow until a pause. Feed only the new samples to each live preview."""
    def __init__(self, lang):
        self.lib = library()
        self.lang = lang.encode()
        self.drafts = {}
        self.err = C.create_string_buffer(512)
        weights, vad = (gzip.decompress(cached(name).read_bytes()) for name in files(lang))
        self.model = self.lib.tinyasr_load(weights, len(weights), vad, len(vad), self.err, len(self.err))
        self._check(self.model)
        self.lib.tinyasr_set_threads(self.model, 4)

    def _check(self, handle):
        if not handle:
            raise RuntimeError('TinyASR: ' + self.err.value.decode(errors='replace'))

    def _discard(self, src):
        draft = self.drafts.pop(src, None)
        if draft:
            self.lib.tinyasr_session_free(draft[0])

    def close(self):
        for src in list(self.drafts):
            self._discard(src)
        if self.model:
            self.lib.tinyasr_free(self.model)
            self.model = None

    def _final(self, pcm):
        # Re-decode the bounded utterance with full context, for both files and live speech.
        handle = self.lib.tinyasr_file_new(self.model, self.lang, 4, self.err, len(self.err))
        self._check(handle)
        try:
            self.lib.tinyasr_file_push(handle, pcm.ctypes.data, len(pcm))
            self.lib.tinyasr_file_finish(handle)
            words = []
            while raw := self.lib.tinyasr_file_next(handle):
                words.extend(json.loads(raw))
            return words
        finally:
            self.lib.tinyasr_file_free(handle)

    def decode(self, audio, src, start, final):
        pcm = np.ascontiguousarray(audio, dtype=np.float32)
        if final:
            self._discard(src)
            words = self._final(pcm)
        else:
            if src not in self.drafts or self.drafts[src][1] != start:
                self._discard(src)
                handle = self.lib.tinyasr_session_new(self.model, self.lang, None, 4, 0,
                                                      self.err, len(self.err))
                self._check(handle)
                self.drafts[src] = (handle, start, 0, [])
            handle, _, count, committed = self.drafts[src]
            tail = pcm[count:]
            events = self.lib.tinyasr_session_push(handle, tail.ctypes.data, len(tail))
            partial = []
            for event in json.loads(events):
                if event['type'] == 'commit':
                    committed.extend(event['words'])
                elif event['type'] == 'partial':
                    partial = event['open'] + event['tail']
            self.drafts[src] = (handle, start, len(pcm), committed)
            words = committed + partial
        return ''.join(('' if word.get('join') else ' ') + word['text'] for word in words).strip()
