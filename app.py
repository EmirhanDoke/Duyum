if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()

from bisect import bisect_right
from collections import deque
from datetime import datetime
from html import escape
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
from ui_messages import message, source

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


def app_version():
    if getattr(sys, 'frozen', False):
        from Foundation import NSBundle
        return NSBundle.mainBundle().objectForInfoDictionaryKey_('CFBundleShortVersionString')
    return os.environ.get('DUYUM_VERSION') or (audio.ROOT / 'VERSION').read_text().strip()


def stamp(seconds, subtitle=False):
    t, ms = divmod(max(0,round(seconds * 1000)),1000)
    h,t = divmod(t,3600)
    return f'{h:02}:{t//60:02}:{t%60:02}' + (f',{ms:03}' if subtitle else '')

def subtitle(row, language='tr'):
    label = row['src']
    return (source(label, language) + ' · ' if label == 'Sen' or label.startswith('Kişi ') else '') + row['text']

def render(rows, fmt, language='tr'):
    if fmt in ('pdf', 'rtf'):
        from rich_export import rich_export
        entries = ((r['src'], stamp(r['start']), r['text']) for r in rows)
        return rich_export(entries, fmt, language)
    if fmt == 'srt':
        return '\n\n'.join(f"{i}\n{stamp(r['start'],True)} --> {stamp(r['end'],True)}\n{subtitle(r, language)}" for i,r in enumerate(rows,1))+'\n'
    return '\n'.join(f"[{stamp(r['start'])}] {source(r['src'], language)} · {r['text']}" for r in rows)

def chosen(value):
    return value if isinstance(value,str) else str(value[0])

class Bridge:
    def __init__(self, folder=LIB):
        self._folder = folder
        try:
            saved = (folder / '.ui-language').read_text().strip()
        except (OSError, UnicodeError):
            saved = None
        self._ui_language = 'en' if saved == 'en' else 'tr'
        self._lock = threading.RLock()
        self._downloading = False
        try:
            engine = (folder / '.engine').read_text().strip()
        except (OSError, UnicodeError):
            engine = None
        self._engine = 'tinyasr' if engine == 'tinyasr' else 'whisper'
        self._file = None
        self._window = None
        self._stop = threading.Event()
        self._busy = False
        self._level = self._tick = self._began = self._elapsed = 0.
        self._meta = {}
        self._rows = []
        self._draft = {}
        self._status = 'idle'
        self._error = ''
        self._warning = ''
        self._total = 0
        self._rev = 0
        self._sync_rev = 0
        self._inserts = deque(maxlen=256)
        self._thread = None
        self._capture = None

    def _text(self, text):
        return message(text, self._ui_language)

    def _localization(self):
        if self._ui_language == 'en':
            return {'global.saveFile': 'Export', 'global.quit': 'Quit Duyum', 'global.cancel': 'Cancel'}
        return {'global.saveFile': 'Dışa aktar', 'global.quit': 'Duyum’dan çık', 'global.cancel': 'Vazgeç'}

    def set_ui_language(self, language):
        if language not in ('tr', 'en'):
            raise ValueError(self._text('Geçersiz arayüz dili.'))
        with self._lock:
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            (self._folder / '.ui-language').write_text(language)
            self._ui_language = language
            if self._window:
                self._window.localization.update(self._localization())
            return self._messages()

    def _html(self):
        html = (audio.ROOT / 'ui/dist/index.html').read_text()
        attrs = f'lang="{self._ui_language}" data-theme="{self._theme()}" data-live-mode="{self._live_mode()}"'
        attrs += f' data-version="{escape(app_version())}"'
        attrs += f' data-engine="{self._engine}"'
        return html.replace('<html lang="tr"', f'<html {attrs}', 1)

    def memory_bytes(self):
        return _memory_bytes()

    def _check_language(self, lang):
        if lang not in LANGS or (self._engine == 'tinyasr' and lang == 'auto'):
            raise ValueError(self._text('Konuşma dilini seçin.'))

    def set_engine(self, engine):
        with self._lock:
            if engine not in ('whisper', 'tinyasr') or self._busy or self._downloading:
                raise ValueError(self._text('Tanıma motoru değiştirilemedi.'))
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            (self._folder / '.engine').write_text(engine)
            self._engine = engine
            if engine == 'tinyasr':
                audio.release_whisper()

    def model_info(self, lang):
        with self._lock:
            self._check_language(lang)
            engine = self._engine
        return audio.model_info(engine, lang)

    def download_model(self, lang):
        with self._lock:
            self._check_language(lang)
            if self._busy or self._downloading:
                raise ValueError(self._text('Önce geçerli işlemin bitmesini bekleyin.'))
            self._downloading = True
            engine = self._engine
        try:
            audio.download_model(engine, lang)
            return audio.model_info(engine, lang)
        except RuntimeError as exc:
            raise RuntimeError(self._text(str(exc))) from exc
        finally:
            with self._lock:
                self._downloading = False

    def _live_mode(self):
        try:
            if (self._folder / '.live-mode').read_text().strip() == 'optimized':
                return 'optimized'
        except (OSError, UnicodeError):
            pass
        return 'standard'

    def set_live_mode(self, mode):
        if mode not in ('standard', 'optimized'):
            raise ValueError(self._text('Geçersiz çalışma modu.'))
        with self._lock:
            if self._busy:
                raise ValueError(self._text('Modu değiştirmek için önce oturumu durdurun.'))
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
            raise ValueError(self._text('Geçersiz tema.'))
        self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        (self._folder / '.theme').write_text(name)
        self._window_theme(name)

    def open_history_folder(self):
        try:
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            subprocess.run(['/usr/bin/open', self._folder], check=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RuntimeError(self._text('Geçmiş klasörü Finder’da açılamadı.')) from exc

    def choose(self):
        if self._busy:
            return None
        types = TYPES.replace('Ses ve video', 'Audio and video') if self._ui_language == 'en' else TYPES
        value = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=(types,))
        if value:
            self._file = Path(chosen(value))
            return dict(name=self._file.name,size=self._file.stat().st_size)

    def start(self, kind, lang, mic, save, speakers=None):
        with self._lock:
            self._check_language(lang)
            if self._busy or self._downloading or kind not in ('live','file'):
                raise ValueError(self._text('Oturum başlatılamadı.'))
            if speakers is None:
                speakers = kind == 'live'
            path = self._file if kind == 'file' else None
            if kind == 'file' and (not path or not path.is_file()):
                raise ValueError(self._text('Ses dosyasını yeniden seçin.'))
            now = datetime.now()
            self._meta = dict(id=uuid.uuid4().hex,title=path.name if path else now.strftime('Toplantı · %d.%m %H:%M'),
                              kind=kind,date=now.isoformat(timespec='seconds'),lang=lang,engine=self._engine)
            self._status = 'loading' if self.model_info(lang)['ready'] else 'downloading'
            self._warning = ''
            self._stop.clear()
            self._busy = True
            self._rows, self._draft, self._error = [], {}, ''
            self._rev += 1
            self._inserts.clear()
            self._sync_rev = self._rev
            self._level = self._began = self._elapsed = self._total = 0.
            optimized = kind == 'live' and self._live_mode() == 'optimized'
            self._thread = threading.Thread(target=self._run,
                args=(path,lang,mic,save,speakers,optimized),daemon=True)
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
        self._warning = reason

    def _run(self, path, lang, mic, save, speakers, optimized):
        received = False
        previews = audio.WhisperPreviews() if optimized and self._engine == 'whisper' else None

        def emit(src,x,a,b,final):
            if self._stop.is_set() and path:
                return
            if self._engine == 'tinyasr':
                text = model.decode(x, src, a, final)
            elif previews is not None:
                text = previews.decode(x, model, lang, src, a, final)
            else:
                text = audio.decode(x, model, lang)
            row = dict(src=src,start=round(a,3),end=round(b,3),text=text)
            self._publish(row, final)

        def process(emit):
            nonlocal received
            tracks = {}
            diarizer = None
            track_type = partial(audio.Track, optimized=True) if optimized else audio.Track
            try:
                if speakers:
                    self._status = 'speakers'
                    diarizer = LiveSpeakers(emit, self._speaker_warning, track=track_type,
                                            cancel=self._stop, live=path is None)
                    if self._stop.is_set():
                        return
                    tracks['Dosya' if path else 'Sistem'] = diarizer
                if path:
                    stream = audio.file_audio(path,self._stop,self._file_ready,self._attach)
                else:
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
                if path and self._stop.is_set():
                    return
                self._status = 'finishing'
                for track in tracks.values():
                    track.flush()
            finally:
                if diarizer:
                    diarizer.close()

        try:
            with audio.inference_session(self._engine, lang) as model:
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
            return self.state(self._rev)

    def _publish(self, row, final):
        with self._lock:
            src = row['src']
            if not final:
                if not row['text']:
                    return
                self._draft[src] = dict(row, draft=True)
            else:
                removed = self._draft.pop(src, None)
                if row['text']:
                    # An earlier microphone turn may finish after a system turn.
                    index = bisect_right(self._rows, row['start'], key=lambda r: r['start'])
                    self._rows.insert(index, row)
                    if len(self._inserts) == self._inserts.maxlen:
                        self._sync_rev = self._inserts[0][0]
                    self._inserts.append((self._rev + 1, index, row))
                elif removed is None:
                    return
            self._rev += 1

    def _messages(self):
        warning = self._text(self._warning)
        if warning:
            if self._meta.get('kind') == 'file':
                warning += ' ' + self._text('Dosyanın kalan kısmı kişi ayrımı olmadan işlenecek.')
            else:
                warning += ' ' + self._text('Toplantı metni “Sistem” etiketiyle devam edecek.')
        return dict(error=self._text(self._error), warning=warning)

    def state(self, rev=-1):
        with self._lock:
            now = time.monotonic()
            result = dict(busy=self._busy,status=self._status,**self._messages(),total=self._total,rev=self._rev,
                          seconds=now-self._began if self._began else self._elapsed,
                          level=self._level if now-self._tick < .25 else 0)
            if self._sync_rev <= rev < self._rev:
                # Positions refer to finalized rows only, in insertion order.
                changes = []
                for version, index, row in reversed(self._inserts):
                    if version <= rev:
                        break
                    changes.append((index, row))
                result['inserts'] = changes[::-1]
                result['drafts'] = list(self._draft.values())
            elif rev != self._rev:
                # First read, a new session or a client behind the bounded log.
                result['rows'] = sorted([*self._rows,*self._draft.values()],key=lambda r:r['start'])
            return result

    def _path(self, key):
        if not re.fullmatch('[0-9a-f]{32}',key):
            raise ValueError(self._text('Geçersiz kayıt.'))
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

    def _snapshot(self, key):
        with self._lock:
            rows = self.read(key)['rows'] if key else list(self._rows)
            return rows, self._ui_language

    def _content(self,key,fmt):
        rows, language = self._snapshot(key)
        return render(rows, fmt, language)

    def copy(self,key):
        import AppKit
        board = AppKit.NSPasteboard.generalPasteboard()
        text = self._content(key,'txt')
        board.clearContents()
        return bool(board.setString_forType_(text, AppKit.NSPasteboardTypeString))

    def export(self,key,fmt):
        if fmt not in ('txt', 'srt', 'pdf', 'rtf'):
            raise ValueError(self._text('Geçersiz dosya biçimi.'))
        rows, language = self._snapshot(key)
        result = self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='Duyum-'+datetime.now().strftime('%Y-%m-%d-%H%M')+'.'+fmt)
        if result:
            dest = Path(chosen(result))
            if dest.suffix.lower() != '.'+fmt:
                raise ValueError(self._text('Dosya uzantısı .{fmt} olmalı.').format(fmt=fmt))
            content = render(rows, fmt, language)
            dest.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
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
    theme = api._theme()
    win = webview.create_window('Duyum',html=api._html(),js_api=api,width=1170,height=800,min_size=MIN_SIZE,
                                background_color=THEMES[theme],text_select=True)
    api._window = win
    win.events.before_show += lambda: api._window_theme(theme)
    win.events.closed += api._close
    webview.start(gui='cocoa',localization=api._localization())

if __name__ == '__main__':
    main()
