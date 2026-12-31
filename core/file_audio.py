from collections import deque
import struct
import subprocess
import threading

from core.paths import ASSETS, FRAME, RATE, WINDOWS

CAPTURE = ASSETS / ('DuyumCapture.exe' if WINDOWS else 'DuyumCapture')


def file_audio(path, stop, ready, attach):
    # Both readers send a Float64 duration. Media Foundation also reports
    # the native sample rate and channel count before its Float32 stream.
    cmd = [str(CAPTURE), '--file', str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,
                          creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0) as proc:
        attach(proc)
        # Drain framework diagnostics while PCM flows, keeping only the final message.
        errors = deque(maxlen=1)
        reader = threading.Thread(target=errors.extend, args=(proc.stderr,), daemon=True)
        reader.start()
        n = 0
        try:
            header = proc.stdout.read(8)
            if len(header) == 8 and not stop.is_set():
                ready(struct.unpack('<d', header)[0])
                converter = None
                channels = 1
                if WINDOWS:
                    from platforms.windows.capture import Mono
                    rate, channels = struct.unpack('<II', proc.stdout.read(8))
                    if not 1 <= channels <= 64 or not 1 <= rate <= 768000:
                        raise RuntimeError('Geçersiz ses paketi.')
                    converter = Mono(rate, channels)
                while not stop.is_set():
                    raw = proc.stdout.read(4 * channels * FRAME * 32)
                    last = not raw
                    if stop.is_set():
                        break
                    if len(raw) % (4 * channels):
                        raise RuntimeError('Dosya okunurken ses akışı kesildi.')
                    if converter:
                        raw = converter.convert(raw, last=last)
                    if raw:
                        n += len(raw)//4
                        yield 'Dosya', raw, n/RATE, False
                    if last:
                        break
            if not stop.is_set() and (proc.wait() or not n):
                reader.join()
                if errors and proc.returncode == 1:
                    raise RuntimeError(errors[-1].decode(errors='replace').strip())
                raise RuntimeError('Dosyada okunabilir bir ses parçası bulunamadı.')
        finally:
            if proc.poll() is None:
                proc.kill()
            reader.join()
            attach(None)
