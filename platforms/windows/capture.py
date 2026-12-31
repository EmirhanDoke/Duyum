"""Independent WASAPI loopback and microphone inputs."""
from contextlib import ExitStack
import queue
import threading
import time

import numpy as np
import soxr

from core.paths import RATE


class Mono:
    def __init__(self, rate, channels):
        self.channels = channels
        self.stream = soxr.ResampleStream(rate, RATE, 1, dtype='float32', quality='HQ')

    def convert(self, data, last=False):
        pcm = np.frombuffer(data, '<f4').reshape(-1, self.channels).mean(axis=1)
        return self.stream.resample_chunk(pcm, last=last).tobytes()


def live_audio(source, stop, ready, level, attach):
    import pyaudiowpatch as pa
    packets = queue.Queue(maxsize=1500)
    overflow = threading.Event()

    def callback(source):
        def enqueue(data, frames, timing, flags):
            if stop.is_set():
                return None, pa.paComplete
            if flags & pa.paInputOverflow:
                overflow.set()
            try:
                packets.put_nowait((source, data, time.monotonic()))
            except queue.Full:
                overflow.set()
            return None, pa.paContinue
        return enqueue

    with ExitStack() as stack:
        audio = pa.PyAudio()
        stack.callback(audio.terminate)
        streams, converters, clocks = [], {}, {}
        sources = {'system': ('Sistem',), 'both': ('Sistem', 'Mikrofon'),
                   'microphone': ('Mikrofon',)}[source]
        for src in sources:
            try:
                info = (audio.get_default_wasapi_loopback() if src == 'Sistem'
                        else audio.get_default_wasapi_device(d_in=True))
                rate, channels = int(info['defaultSampleRate']), int(info['maxInputChannels'])
                converters[src] = Mono(rate, channels)
                stream = audio.open(input=True, input_device_index=info['index'],
                                    channels=channels, rate=rate, format=pa.paFloat32,
                                    frames_per_buffer=rate // 25, stream_callback=callback(src), start=False)
                stack.callback(stream.close)
                streams.append(stream)
            except (OSError, ValueError, LookupError) as exc:
                raise RuntimeError('Varsayılan ses çıkışı açılamadı.' if src == 'Sistem'
                                   else 'Mikrofon açılamadı. Windows gizlilik ayarlarını kontrol edin.') from exc

        origin = time.monotonic()
        for stream in streams:
            stream.start_stream()
        ready()
        # Stop accepting new packets, then finish the audio already captured.
        next_check = origin + .5
        while not stop.is_set() or not packets.empty():
            if overflow.is_set():
                raise RuntimeError('Ses işleme kuyruğu doldu. Diğer yoğun uygulamaları kapatıp tekrar deneyin.')
            now = time.monotonic()
            if now >= next_check:
                if not all(s.is_active() for s in streams) and not stop.is_set():
                    raise RuntimeError('Ses bağlantısı kesildi.')
                next_check = now + .5
            try:
                src, data, at = packets.get(timeout=.1)
            except queue.Empty:
                continue
            raw = converters[src].convert(data)
            if raw:
                end = at - origin
                duration = len(raw) / (4 * RATE)
                # A loopback device may stop sending packets while no program is playing.
                if src in clocks:
                    expected = clocks[src] + duration
                    if end - expected > .3:
                        gap = min(2., end - expected)
                        yield src, bytes(round(gap * RATE) * 4), clocks[src] + gap, False
                    else:
                        end = expected
                clocks[src] = max(end, duration)
                level(raw)
                yield src, raw, clocks[src], not stop.is_set() and packets.qsize() < 25
        for src, converter in converters.items():
            tail = converter.convert(b'', last=True)
            if tail:
                yield src, tail, clocks.get(src, 0.) + len(tail) / (4 * RATE), False
