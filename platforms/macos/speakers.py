import os
import select
import struct
import subprocess
import time

import numpy as np
from core.paths import ASSETS
from core.speaker_error import SpeakerError

MODEL = ASSETS / 'models' / 'Sortformer_v2.1.mlmodelc'
HELPER = ASSETS / 'DuyumSpeakers'
HEADER = struct.Struct('<I')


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
