"""Pinned model downloads shared by both platforms."""
from functools import lru_cache
import hashlib
from pathlib import Path


@lru_cache(maxsize=32)
def _verified(path, modified, digest):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest() == digest


def cached(repo, revision, key, size, digest):
    from huggingface_hub import try_to_load_from_cache
    found = try_to_load_from_cache(repo, key, revision=revision)
    if isinstance(found, str):
        path = Path(found)
        try:
            info = path.stat()
            if info.st_size == size and _verified(path, info.st_mtime_ns, digest):
                return path
        except FileNotFoundError:
            pass
    return None


def fetch(repo, revision, key, size, digest):
    from huggingface_hub import hf_hub_download, try_to_load_from_cache
    path = cached(repo, revision, key, size, digest)
    if path is None:
        corrupt = isinstance(try_to_load_from_cache(repo, key, revision=revision), str)
        hf_hub_download(repo, key, revision=revision, force_download=corrupt, token=False)
        path = cached(repo, revision, key, size, digest)
        if path is None:
            raise RuntimeError('Model verification failed.')
    return path
