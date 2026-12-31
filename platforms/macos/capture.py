import queue
import struct
import subprocess
import threading

from core.paths import ASSETS, RATE

CAPTURE = ASSETS / 'DuyumCapture'


def packets(proc, stop, ready, level, out):
    first = None
    try:
        while not stop.is_set():
            header = proc.stdout.read(16)
            if len(header) != 16:
                if stop.is_set():
                    break
                raise RuntimeError(proc.stderr.read().decode(errors='replace')[:600] or 'Ses bağlantısı kesildi.')
            src, n, ms = struct.unpack('<IIQ', header)
            if n == 0:
                ready()
                continue
            if n > RATE * 3 or src > 1:
                raise RuntimeError('Geçersiz ses paketi.')
            buf = proc.stdout.read(4*n)
            if len(buf) != 4*n:
                if stop.is_set():
                    break
                raise RuntimeError('Ses bağlantısı kesildi.')
            if first is None:
                first = ms - round(n*1000/RATE)
                ready()
            level(buf)
            out.put_nowait(('Mikrofon' if src else 'Sistem', buf, (ms-first)/1000))
    except queue.Full:
        out.put(RuntimeError('Ses işleme kuyruğu doldu. Diğer yoğun uygulamaları kapatıp tekrar deneyin.'))
    except Exception as e:
        out.put(e)
    finally:
        out.put(None)

def live_audio(source, stop, ready, level, attach):
    args = {'system': [], 'both': ['--mic'], 'microphone': ['--mic-only']}[source]
    out = queue.Queue(6000)
    with subprocess.Popen([str(CAPTURE), *args],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        attach(proc)
        reader = threading.Thread(target=packets, args=(proc, stop, ready, level, out), daemon=True)
        reader.start()
        try:
            while True:
                if stop.is_set() and proc.poll() is None:
                    proc.terminate()
                try:
                    packet = out.get(timeout=.1)
                except queue.Empty:
                    continue
                if packet is None:
                    break
                if isinstance(packet, Exception):
                    raise packet
                yield *packet, out.qsize() < 65 and not stop.is_set()
        finally:
            if proc.poll() is None:
                proc.kill()
            reader.join(timeout=1)
            attach(None)
