"""Streaming speaker labels for system audio and files. No persistent voice profiles."""
from collections import deque
from pathlib import Path
import os
import select
import struct
import subprocess
import sys
import time

import numpy as np
from engine import RATE, Track

BASE = Path(__file__).resolve().parent
ASSETS = BASE if getattr(sys, 'frozen', False) else BASE / 'work'
MODEL = ASSETS / 'models' / 'Sortformer_v2.1.mlmodelc'
HELPER = ASSETS / 'DuyumSpeakers'
SAMPLES = 1280  # Sortformer 80 ms at 16 kHz
BLOCK = SAMPLES * 4
HEADER = struct.Struct('<I')


class SpeakerError(RuntimeError):
    pass


class Worker:
    def __init__(self, timeout=120, cancel=None):
        self.proc = None
        try:
            self.proc = subprocess.Popen([str(HELPER), str(MODEL)], stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
            if self._read(4, timeout, cancel) != bytes(4):
                raise SpeakerError('Invalid handshake')
        except (OSError, SpeakerError) as exc:
            self.close()
            raise SpeakerError('Sortformer yüklenemedi.') from exc

    def _read(self, size, timeout=8, cancel=None):
        deadline = time.monotonic() + timeout
        result = bytearray()
        pipe = self.proc.stdout
        while len(result) < size:
            remaining = deadline - time.monotonic()
            if cancel is not None and cancel.is_set():
                raise SpeakerError('İptal edildi.')
            if remaining <= 0:
                raise SpeakerError('Sortformer yanıt vermedi.')
            if not select.select([pipe], [], [], min(.15, remaining))[0]:
                continue
            chunk = os.read(pipe.fileno(), size - len(result))
            if not chunk:
                raise SpeakerError('Sortformer kapandı.')
            result.extend(chunk)
        return result

    def infer(self, raw):
        try:
            packet = memoryview(HEADER.pack(len(raw)//4) + raw)
            while packet:
                sent = self.proc.stdin.write(packet)
                if not sent:
                    raise SpeakerError('Sortformer bağlantısı kesildi.')
                packet = packet[sent:]
            count, = HEADER.unpack(self._read(4))
            if count > 128:
                raise SpeakerError('Geçersiz Sortformer yanıtı.')
            return np.frombuffer(self._read(count * 16), '<f4').reshape((-1, 4))
        except OSError as exc:
            raise SpeakerError('Sortformer bağlantısı kesildi.') from exc

    def close(self):
        if self.proc is None:
            return
        p, self.proc = self.proc, None
        p.stdin.close()
        try:
            p.wait(timeout=.5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()


class LiveSpeakers:
    """Delay incoming audio until predictions arrive, then cut at stable turns."""
    def __init__(self, emit, warn, worker=Worker, track=Track, cancel=None, *, live=True):
        self.live = live
        self.fallback = 'Sistem' if live else 'Dosya'
        self.emit, self.warn, self.make_track = emit, warn, track
        self.pending = deque()
        self.lookahead = deque()
        self.rest = b''
        self.cursor = None
        self.sent = 0
        self.slot = None
        self.silent = 0
        self.labels = {}
        self.track = self._track(self.fallback)
        self.worker = None
        try:
            self.worker = worker(cancel=cancel)
        except SpeakerError as e:
            if cancel is None or not cancel.is_set():
                self.warn(str(e))

    def _track(self, label):
        return self.make_track(lambda *args: self.emit(label, *args), self.live)

    def _route(self, final=False):
        # A change needs 3 consecutive dominant frames. Don't alternate labels on overlap.
        while self.lookahead and (final or len(self.lookahead) >= 3):
            candidate = self.lookahead[0][0]
            if (candidate is not None and candidate != self.slot and
                    len(self.lookahead) >= 3 and
                    all(self.lookahead[i][0] == candidate for i in range(3))):
                self.track.flush()
                self.slot = candidate
                label = self.labels.setdefault(candidate, f'Kişi {len(self.labels)+1}')
                self.track = self._track(label)
            _, raw, end, preview = self.lookahead.popleft()
            self.track.feed(raw, end, preview and not final)
            # Don't assign unknown speech after a pause to the last known speaker.
            self.silent = self.silent + 1 if candidate is None else 0
            if self.slot is not None and self.silent >= 10 and not self.track.frames:
                self.slot = None
                self.track = self._track(self.fallback)

    def _infer(self, raw):
        try:
            scores = self.worker.infer(raw)
            for frame in scores:
                if not self.pending:
                    break
                slot = int(frame.argmax())
                if frame[slot] < .45 or frame[slot] - np.partition(frame, -2)[-2] < .09:
                    slot = None
                self.lookahead.append((slot, *self.pending.popleft()))
            if len(self.pending) > 40:
                raise SpeakerError('Konuşmacı analizi gecikti.')
        except SpeakerError as e:
            self.warn(str(e))
            self.close()
            self._route(True)
            self.track.flush()
            self.track = self._track(self.fallback)
            while self.pending:
                self.track.feed(*self.pending.popleft())
        self._route()

    def feed(self, raw, end, preview=True):
        if not self.worker:
            self.track.feed(self.rest + raw, end, preview)
            self.rest = b''
            return
        start = end - len(raw)/(4*RATE)
        if self.cursor is None:
            self.cursor = start
        gap = start - self.cursor - len(self.rest)/(4*RATE)
        if gap > .30:
            # Some devices stop delivering buffers during silence. Close the previous turn.
            silence = min(round(gap * RATE), RATE * 2)
            self._append(bytes(4*silence), False)
            self.cursor = start - len(self.rest)/(4*RATE)
        self._append(raw, preview)

    def _append(self, raw, preview):
        data = self.rest + raw
        n = len(data)//BLOCK
        self.rest = data[n*BLOCK:]
        for i in range(n):
            block = data[i*BLOCK:(i+1)*BLOCK]
            self.cursor += SAMPLES/RATE
            if not self.worker:
                self.track.feed(block, self.cursor, preview)
                continue
            self.pending.append((block, self.cursor, preview))
            self.sent += 1
            if self.sent == 2:
                self._infer(self.pending[-2][0]+self.pending[-1][0])
                self.sent = 0

    def flush(self):
        if self.worker:
            tail = self.pending[-1][0] if self.sent else b''
            if self.rest:
                self.pending.append((self.rest, self.cursor + len(self.rest)/(4*RATE), False))
                tail += self.rest
                self.rest = b''
            if tail:
                self._infer(tail)
            if self.worker:
                self._infer(b'')
            self._route(True)
            while self.pending:
                self.track.feed(*self.pending.popleft())
        elif self.rest:
            self.track.feed(self.rest, self.cursor + len(self.rest)/(4*RATE), False)
        self.track.flush()

    def close(self):
        if self.worker:
            self.worker.close()
            self.worker = None
