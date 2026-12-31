import os
from pathlib import Path
import sys

MODEL = 'mlx-community/whisper-large-v3-turbo'
WHISPER_BYTES = 1_613_977_612
# Only unused MLX buffers. Leave model weights and working memory unrestricted.
MLX_CACHE_LIMIT = 512 * 1024**2

def model_dir():
    cache = Path(os.getenv('HF_HUB_CACHE', Path(os.getenv('HF_HOME', Path.home()/'.cache/huggingface'))/'hub'))
    snapshots = cache / ('models--' + MODEL.replace('/', '--')) / 'snapshots'
    for path in sorted(snapshots.glob('*')):
        if (path/'config.json').is_file() and (path/'weights.safetensors').is_file():
            return str(path)
    return None

def download():
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL, allow_patterns=['config.json', 'weights.safetensors'], token=False)


def release_whisper():
    module = sys.modules.get('mlx_whisper.transcribe')
    if module is not None:
        module.ModelHolder.model = None
        module.ModelHolder.model_path = None
        sys.modules['mlx.core'].clear_cache()


def clear_cache():
    mx = sys.modules.get('mlx.core')
    if mx is not None:
        mx.clear_cache()


def load(location):
    import mlx.core as mx
    from mlx_whisper.transcribe import ModelHolder
    mx.set_cache_limit(MLX_CACHE_LIMIT)
    ModelHolder.get_model(location, mx.float16)
    return location


def decode(audio, location, lang):
    from mlx_whisper import transcribe
    result = transcribe(audio, path_or_hf_repo=location, language=None if lang == 'auto' else lang,
                        temperature=0., condition_on_previous_text=False, verbose=None)
    return ' '.join(s['text'].strip() for s in result['segments']
                    if s.get('compression_ratio', 0) < 2.7 and s.get('avg_logprob', 0) > -1.35).strip()
