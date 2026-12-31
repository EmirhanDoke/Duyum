"""whisper.cpp CPU backend. Only verified local models and in-memory PCM reach the binding."""
from functools import lru_cache
import os

from core import models

WHISPER_BYTES = 574_041_195
MODEL = ('ggerganov/whisper.cpp', '5359861c739e955e79d9a303bcbc70fb988958b1',
         'ggml-large-v3-turbo-q5_0.bin', WHISPER_BYTES,
         '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2')


def model_dir():
    return models.cached(*MODEL)


def download():
    models.fetch(*MODEL)


@lru_cache(maxsize=1)
def load(location):
    from pywhispercpp.model import Model
    return Model(str(location), context_params={'use_gpu': False},
                 n_threads=max(1, min(8, (os.cpu_count() or 4) // 2)),
                 no_context=True, print_progress=False, print_realtime=False,
                 print_timestamps=False, suppress_blank=True, temperature=0.)


def decode(audio, model, lang):
    segments = model.transcribe(audio, language=lang)
    return ' '.join(s.text.strip() for s in segments if s.text.strip())


def release_whisper():
    load.cache_clear()


def clear_cache():
    # No global allocator cache in whisper.cpp. Keep only the active model.
    pass
