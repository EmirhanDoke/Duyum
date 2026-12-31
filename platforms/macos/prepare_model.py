"""Fetch the pinned Core ML model at build time, never during live capture."""
from pathlib import Path
from huggingface_hub import snapshot_download

MODEL = 'Sortformer_v2.1.mlmodelc'
REV = 'ae9a27ab45dc0aa3abede7d2d6bad2b7a69aa6d1'
if __name__ == '__main__':
    directory = Path(__file__).resolve().parents[2] / 'work' / 'models'
    snapshot_download('FluidInference/diar-streaming-sortformer-coreml',
                      revision=REV, allow_patterns=[MODEL+'/*'], local_dir=directory)
    root = directory / MODEL
    assert (root/'coremldata.bin').is_file()
    assert sum(f.stat().st_size for f in root.glob('model*/weights/*.bin')) > 100_000_000
