"""Streaming Sortformer v2.1. Keep a short FIFO and representative frames per speaker."""
import numpy as np

from core import models
from core.speaker_error import SpeakerError

REPO = 'ardaminsin/diar_streaming_sortformer_4spk-v2.1-onnx'
REV = 'a274d1d4033c58f9ba508a4189ecc79995a8d55d'
FILES = (
    ('mel.onnx', 135261, 'a0c233da80fcc5b7ca8b10f852f9809754e1f97d96e23fe75448adddf0980b14'),
    ('step.onnx', 492255963, 'e7240ce92b02cbd48063b7c15145cc1a44c7c7310b09950d303dba4245276d69'),
)
FRAME = 1280 * 4
CHUNK, RIGHT, FIFO = 8, 8, 40


class Worker:
    def __init__(self, cancel=None):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3
        options.inter_op_num_threads = 1
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')

        def load(asset):
            if cancel and cancel.is_set():
                raise SpeakerError('İptal edildi.')
            path = models.fetch(REPO, REV, *asset)
            return ort.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])

        try:
            self.mel, self.step = map(load, FILES)
        except Exception as exc:
            raise SpeakerError('Sortformer yüklenemedi.') from exc
        self.samples = self.left = b''
        self.cache = self.fifo = np.empty((1, 0, 512), np.float32)

    def _advance(self, count):
        audio = self.left + self.samples[:(count + RIGHT) * FRAME]
        left = len(self.left) // FRAME
        audio = audio.ljust((left + count + RIGHT) * FRAME, b'\x00')
        features, lengths = self.mel.run(None, {'audio': np.frombuffer(audio, '<f4')[None]})
        scores, embeddings, _ = self.step.run(None, {
            'chunk': features.transpose(0, 2, 1), 'chunk_lengths': lengths,
            'spkcache': self.cache, 'fifo': self.fifo,
        })
        start = self.cache.shape[1] + self.fifo.shape[1] + left
        self.fifo = np.concatenate((self.fifo, embeddings[:, left:left+count]), axis=1)
        expired = self.fifo.shape[1] - FIFO
        if expired > 0:
            history = np.concatenate((self.cache, self.fifo[:, :expired]), axis=1)
            self.fifo = self.fifo[:, expired:].copy()
            # Keep a chronological, bounded sample of confident, non-overlapping voices.
            prior = scores[0, :history.shape[1]]
            best = prior.argmax(axis=1)
            margin = prior.max(axis=1) - np.partition(prior, -2, axis=1)[:, -2]
            keep = []
            for slot in range(4):
                indices = np.flatnonzero((best == slot) & (margin > .25))
                keep.extend(indices[margin[indices].argsort()[-44:]])
            keep.extend(np.flatnonzero(prior.max(axis=1) < .2)[-12:])
            self.cache = history[:, sorted(keep), :]
        self.left = self.samples[(count-1)*FRAME:count*FRAME]
        self.samples = self.samples[count*FRAME:]
        return scores[0, start:start+count].copy()

    def infer(self, raw):
        self.samples += raw
        results = []
        try:
            while len(self.samples) >= (CHUNK + RIGHT) * FRAME or (not raw and self.samples):
                count = min(CHUNK, (len(self.samples) + FRAME - 1) // FRAME)
                results.extend(self._advance(count))
        except Exception as exc:
            raise SpeakerError('Sortformer çalıştırılamadı.') from exc
        return results

    def close(self):
        self.mel = self.step = None
        self.samples = self.left = b''
