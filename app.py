if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()

from datetime import datetime
from pathlib import Path
from contextlib import closing
from functools import partial
import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
import webview
import engine as audio
from speakers import LiveSpeakers

LIB = Path.home() / 'Library/Application Support/Duyum'
TYPES = 'Ses ve video (*.wav;*.mp3;*.m4a;*.aac;*.flac;*.ogg;*.opus;*.aiff;*.aif;*.caf;*.mp4;*.mov;*.m4v;*.webm;*.mkv)'
LANGS = ('tr','auto','en','de','es','fr','it','ru','ar','nl','ja','zh')

THEMES = {'light': '#f5f6fa', 'dim': '#303440', 'dark': '#111218'}
MIN_SIZE = (435, 315)

# Darwin sys/resource.h, RUSAGE_INFO_V0. The footprint includes compressed memory.
class _Usage(ctypes.Structure):
    _fields_ = [('uuid', ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64) for name in (
            'user', 'system', 'idle_wakes', 'interrupt_wakes', 'pageins',
            'wired', 'resident', 'footprint', 'start', 'exit')
    ]


def _memory_bytes():
    proc = ctypes.CDLL('/usr/lib/libproc.dylib')
    pid = os.getpid()
    children = (ctypes.c_int * 64)()
    count = proc.proc_listchildpids(pid, children, ctypes.sizeof(children))
    usage = _Usage()
    if proc.proc_pid_rusage(pid, 0, ctypes.byref(usage)) != 0:
        return None
    total = usage.footprint
    for child in children[:max(0, count)]:
        if child > 0 and proc.proc_pid_rusage(child, 0, ctypes.byref(usage)) == 0:
            total += usage.footprint
    return total


def stamp(seconds, subtitle=False):
    t, ms = divmod(max(0,round(seconds * 1000)),1000)
    h,t = divmod(t,3600)
    return f'{h:02}:{t//60:02}:{t%60:02}' + (f',{ms:03}' if subtitle else '')

def subtitle(row):
    label = row['src']
    return (label + ' · ' if label == 'Sen' or label.startswith('Kişi ') else '') + row['text']

def render(rows, fmt):
    if fmt == 'srt':
        return '\n\n'.join(f"{i}\n{stamp(r['start'],True)} --> {stamp(r['end'],True)}\n{subtitle(r)}" for i,r in enumerate(rows,1))+'\n'
    return '\n'.join(f"[{stamp(r['start'])}] {r['src']} · {r['text']}" for r in rows)

def chosen(value):
    return value if isinstance(value,str) else str(value[0])

class Bridge:
    def __init__(self, folder=LIB):
        self._folder = folder
        self._lock = threading.RLock()
        self._file = None
        self._window = None
        self._stop = threading.Event()
        self._busy = False
        self._level = self._tick = self._began = self._elapsed = 0.
        self._rows = []
        self._draft = {}
        self._status = 'idle'
        self._error = ''
        self._warning = ''
        self._total = 0
        self._rev = 0
        self._thread = None
        self._capture = None

    def memory_bytes(self):
        return _memory_bytes()

    def _live_mode(self):
        try:
            if (self._folder / '.live-mode').read_text().strip() == 'optimized':
                return 'optimized'
        except (OSError, UnicodeError):
            pass
        return 'standard'

    def set_live_mode(self, mode):
        if mode not in ('standard', 'optimized'):
            raise ValueError('Geçersiz çalışma modu.')
        with self._lock:
            if self._busy:
                raise ValueError('Modu değiştirmek için önce oturumu durdurun.')
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            (self._folder / '.live-mode').write_text(mode)

    def _theme(self):
        try:
            name = (self._folder / '.theme').read_text().strip()
            if name in THEMES:
                return name
        except (OSError, UnicodeError):
            pass
        return 'light'

    def _window_theme(self, name):
        if not self._window or not self._window.native:
            return
        import AppKit
        def apply():
            window = self._window.native
            appearance = AppKit.NSAppearanceNameAqua if name == 'light' else AppKit.NSAppearanceNameDarkAqua
            window.setAppearance_(AppKit.NSAppearance.appearanceNamed_(appearance))
            rgb = bytes.fromhex(THEMES[name][1:])
            window.setBackgroundColor_(AppKit.NSColor.colorWithSRGBRed_green_blue_alpha_(
                rgb[0]/255, rgb[1]/255, rgb[2]/255, 1))
            window.setTitlebarAppearsTransparent_(True)
        AppKit.NSOperationQueue.mainQueue().addOperationWithBlock_(apply)

    def set_theme(self, name):
        if name not in THEMES:
            raise ValueError('Geçersiz tema.')
        self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        (self._folder / '.theme').write_text(name)
        self._window_theme(name)

    def open_history_folder(self):
        try:
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            subprocess.run(['/usr/bin/open', self._folder], check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RuntimeError('Geçmiş klasörü Finder’da açılamadı.') from exc

    def choose(self):
        if self._busy:
            return None
        value = self._window.create_file_dialog(webview.FileDialog.OPEN,file_types=(TYPES,))
        if value:
            self._file = Path(chosen(value))
            return dict(name=self._file.name,size=self._file.stat().st_size)

    def start(self, kind, lang, mic, save, speakers=True):
        with self._lock:
            if self._busy or lang not in LANGS or kind not in ('live','file'):
                raise ValueError('Oturum başlatılamadı.')
            path = self._file if kind == 'file' else None
            if kind == 'file' and (not path or not path.is_file()):
                raise ValueError('Ses dosyasını yeniden seçin.')
            now = datetime.now()
            self._meta = dict(id=uuid.uuid4().hex,title=path.name if path else now.strftime('Toplantı · %d.%m %H:%M'),
                              kind=kind,date=now.isoformat(timespec='seconds'),lang=lang)
            self._status = 'loading' if audio.model_dir() else 'downloading'
            self._warning = ''
            self._stop.clear()
            self._busy = True
            self._rows, self._draft, self._error = [], {}, ''
            self._rev += 1
            self._level = self._began = self._elapsed = self._total = 0.
            optimized = kind == 'live' and self._live_mode() == 'optimized'
            self._thread = threading.Thread(target=self._run,
                args=(path,lang,mic,save,speakers and not path,optimized),daemon=True)
            self._thread.start()
            return self.state()

    def _attach(self,proc):
        with self._lock:
            self._capture = proc
            if proc and self._stop.is_set():
                proc.terminate()

    def _ready(self):
        with self._lock:
            if not self._began and not self._stop.is_set():
                self._began = time.monotonic()
                self._status = 'live'

    def _file_ready(self, seconds):
        with self._lock:
            if not self._stop.is_set():
                self._total = seconds
                self._status = 'file'

    def _meter(self, raw):
        now = time.monotonic()
        amp = float(abs(audio.np.frombuffer(raw,'<f4')).max())
        self._level = max(min(1.,amp**.55*1.8),self._level*max(0.,1-6*(now-self._tick)))
        self._tick = now

    def _speaker_warning(self, reason):
        self._warning = reason + ' Toplantı metni “Sistem” etiketiyle devam edecek.'

    def _run(self, path, lang, mic, save, speakers, optimized):
        received = False
        def emit(src,x,a,b,final):
            if self._stop.is_set() and path:
                return
            text = audio.decode(x,model,lang)
            row = dict(src=src,start=round(a,3),end=round(b,3),text=text)
            with self._lock:
                if final:
                    self._draft.pop(src,None)
                    if text:
                        self._rows.append(row)
                        self._rows.sort(key=lambda r:r['start'])
                elif text:
                    self._draft[src] = dict(row,draft=True)
                self._rev += 1

        def process(emit):
            nonlocal received
            tracks = {}
            diarizer = None
            track_type = partial(audio.Track, optimized=True) if optimized else audio.Track
            try:
                if path:
                    stream = audio.file_audio(path,self._stop,self._file_ready,self._attach)
                else:
                    if speakers:
                        self._status = 'speakers'
                        diarizer = LiveSpeakers(emit,self._speaker_warning,track=track_type,cancel=self._stop)
                        if self._stop.is_set():
                            return
                        tracks['Sistem'] = diarizer
                    self._status = 'permission'
                    stream = audio.live_audio(mic,self._stop,self._ready,self._meter,self._attach)
                with closing(stream):
                    for src, buf, end, preview in stream:
                        received = True
                        if speakers and src == 'Mikrofon':
                            src = 'Sen'
                        if src not in tracks:
                            tracks[src] = track_type(lambda *args,s=src: emit(s,*args),not path)
                        tracks[src].feed(buf,end,preview)
                        if path:
                            self._elapsed = end
                self._status = 'finishing'
                for track in tracks.values():
                    track.flush()
            finally:
                if diarizer:
                    diarizer.close()

        try:
            with audio.inference_session() as model:
                if self._stop.is_set():
                    return
                if optimized:
                    audio.parallel_live(process, emit, self.stop)
                else:
                    process(emit)
        except Exception as e:
            if '--check-file' in sys.argv:
                import traceback
                traceback.print_exc()
            self._error = str(e)[:700] or 'Ses işlenemedi.'
        finally:
            with self._lock:
                if self._began:
                    self._elapsed = time.monotonic()-self._began
                    self._began = 0.
                self._draft.clear()
                self._rev += 1
                cancelled = self._stop.is_set() and (path or not received)
                if save and self._rows and not cancelled and not (path and self._error):
                    try:
                        self._folder.mkdir(mode=0o700,parents=True,exist_ok=True)
                        target = self._folder / (self._meta['id']+'.json')
                        tmp = target.with_suffix('.tmp')
                        tmp.write_text(json.dumps(dict(self._meta,rows=self._rows,seconds=self._elapsed),ensure_ascii=False))
                        tmp.replace(target)
                    except OSError:
                        self._error = 'Geçmişe kaydedilemedi. Metni dışa aktarabilirsiniz.'
                self._status = 'error' if self._error else ('cancelled' if cancelled else 'done')
                self._busy = False

    def stop(self):
        with self._lock:
            if self._busy:
                self._status = 'finishing'
                self._stop.set()
                if self._capture and self._capture.poll() is None:
                    self._capture.terminate()
                if self._began:
                    self._elapsed = time.monotonic()-self._began
                    self._began = 0
            return self.state()

    def state(self, rev=-1):
        with self._lock:
            now = time.monotonic()
            result = dict(busy=self._busy,status=self._status,error=self._error,warning=self._warning,total=self._total,rev=self._rev,
                          seconds=now-self._began if self._began else self._elapsed,
                          level=self._level if now-self._tick < .25 else 0)
            if rev != self._rev:
                result['rows'] = sorted([*self._rows,*self._draft.values()],key=lambda r:r['start'])
            return result

    def _path(self, key):
        if not re.fullmatch('[0-9a-f]{32}',key):
            raise ValueError('Geçersiz kayıt.')
        return self._folder / (key+'.json')

    def history(self):
        items = []
        for p in self._folder.glob('*.json'):
            try:
                doc = self.read(p.stem)
                items.append({k:doc[k] for k in ('title','date','id','kind','seconds','lang')})
            except (OSError,ValueError,KeyError):
                continue
        return sorted(items,key=lambda d:d['date'],reverse=True)

    def read(self, key):
        return json.loads(self._path(key).read_text())

    def remove(self,key):
        self._path(key).unlink(missing_ok=True)

    def _content(self,key,fmt):
        with self._lock:
            rows = self.read(key)['rows'] if key else list(self._rows)
        return render(rows,fmt)

    def copy(self,key):
        import AppKit
        board = AppKit.NSPasteboard.generalPasteboard()
        text = self._content(key,'txt')
        board.clearContents()
        return bool(board.setString_forType_(text, AppKit.NSPasteboardTypeString))

    def export(self,key,fmt):
        if fmt not in ('txt','srt'):
            raise ValueError('Geçersiz dosya biçimi.')
        text = self._content(key,fmt)
        result = self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='Duyum-'+datetime.now().strftime('%Y-%m-%d-%H%M')+'.'+fmt)
        if result:
            dest = Path(chosen(result))
            if dest.suffix.lower() != '.'+fmt:
                raise ValueError('Dosya uzantısı .'+fmt+' olmalı.')
            dest.write_text(text,encoding='utf-8')
            return True
        return False

    def _close(self):
        self.stop()
        if self._thread:
            self._thread.join(timeout=5)

def main():
    os.umask(0o077)
    api = Bridge()
    if len(sys.argv)==3 and sys.argv[1]=='--check-file':
        api._file=Path(sys.argv[2]).resolve()
        api.start('file','tr',False,False)
        api._thread.join()
        print(json.dumps(api.state(),ensure_ascii=False),flush=True)
        sys.exit(int(bool(api._error)))
    html = (audio.ROOT/'ui/dist/index.html').read_text()
    theme = api._theme()
    html = html.replace('<html ', f'<html data-theme="{theme}" data-live-mode="{api._live_mode()}" ', 1)
    win = webview.create_window('Duyum',html=html,js_api=api,width=1170,height=800,min_size=MIN_SIZE,
                                background_color=THEMES[theme],text_select=True)
    api._window = win
    win.events.before_show += lambda: api._window_theme(theme)
    win.events.closed += api._close
    webview.start(gui='cocoa',localization={'global.saveFile':'Dışa aktar','global.quit':'Duyum’dan çık'})

if __name__ == '__main__':
    main()
