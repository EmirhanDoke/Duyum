if __name__ == '__main__':
    from multiprocessing import freeze_support
    freeze_support()
    # Windows GUI builds have no console. Libraries use these streams for progress.
    import os
    import sys
    if sys.stdout is None:
        sys.stdout = open(os.devnull, 'w', encoding='utf-8')
    if sys.stderr is None:
        sys.stderr = open(os.devnull, 'w', encoding='utf-8')

from bisect import bisect_right
from collections import deque
from datetime import datetime
from html import escape
from pathlib import Path
from contextlib import closing
from functools import partial
import json
import os
import subprocess
import sys
import threading
import time
import uuid
import webview
from core import engine as audio
from core.history import History
from core.paths import DEFAULT_ENGINE, WINDOWS
from core.speakers import LiveSpeakers
from core.transcription import render, stamp
from core.ui_messages import message

if WINDOWS:
    from platforms.windows import desktop
else:
    from platforms.macos import desktop

LIB = desktop.LIB
app_version = desktop.app_version
TYPES = 'Ses ve video (*.wav;*.mp3;*.m4a;*.aac;*.flac;*.ogg;*.opus;*.aiff;*.aif;*.caf;*.mp4;*.mov;*.m4v;*.webm;*.mkv)'
LANGS = ('tr','auto','en','de','es','fr','it','ru','ar','nl','ja','zh')

THEMES = {'light': '#f5f6fa', 'dim': '#303440', 'dark': '#111218'}
MIN_SIZE = (435, 315)

def chosen(value):
    return value if isinstance(value,str) else str(value[0])

class Bridge:
    def __init__(self, folder=LIB):
        self._folder = folder
        self._history = History(folder)
        try:
            saved = (folder / '.ui-language').read_text(encoding='utf-8').strip()
        except (OSError, UnicodeError):
            saved = None
        self._ui_language = 'en' if saved == 'en' else 'tr'
        self._lock = threading.RLock()
        self._downloading = False
        try:
            engine = (folder / '.engine').read_text(encoding='utf-8').strip()
        except (OSError, UnicodeError):
            engine = None
        self._engine = engine if engine in ('tinyasr', 'whisper') else DEFAULT_ENGINE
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
        html = (audio.ROOT / 'ui/dist/index.html').read_text(encoding='utf-8')
        attrs = f'lang="{self._ui_language}" data-theme="{self._theme()}" data-live-mode="{self._live_mode()}"'
        attrs += f' data-version="{escape(app_version())}"'
        attrs += f' data-engine="{self._engine}"'
        attrs += ' data-platform="windows"' if WINDOWS else ' data-platform="macos"'
        return html.replace('<html lang="tr"', f'<html {attrs}', 1)

    def memory_bytes(self):
        return desktop.memory_bytes()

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
            if (self._folder / '.live-mode').read_text(encoding='utf-8').strip() == 'standard':
                return 'standard'
        except (OSError, UnicodeError):
            pass
        return 'optimized'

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
            name = (self._folder / '.theme').read_text(encoding='utf-8').strip()
            if name in THEMES:
                return name
        except (OSError, UnicodeError):
            pass
        return 'light'

    def _window_theme(self, name):
        if not self._window or not self._window.native:
            return
        desktop.window_theme(self._window.native, name, THEMES[name])

    def set_theme(self, name):
        if name not in THEMES:
            raise ValueError(self._text('Geçersiz tema.'))
        self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        (self._folder / '.theme').write_text(name)
        self._window_theme(name)

    def open_history_folder(self):
        try:
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            desktop.open_folder(self._folder)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RuntimeError(self._text('Geçmiş klasörü açılamadı.')) from exc

    def choose(self):
        if self._busy:
            return None
        types = TYPES.replace('Ses ve video', 'Audio and video') if self._ui_language == 'en' else TYPES
        value = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=(types,))
        if value:
            self._file = Path(chosen(value))
            return dict(name=self._file.name,size=self._file.stat().st_size)

    def start(self, kind, lang, source, save, speakers=None):
        with self._lock:
            self._check_language(lang)
            if self._busy or self._downloading or kind not in ('live','file'):
                raise ValueError(self._text('Oturum başlatılamadı.'))
            # Older clients sent a boolean indicating whether to add the microphone.
            if isinstance(source, bool):
                source = 'both' if source else 'system'
            if source not in ('system', 'both', 'microphone'):
                raise ValueError(self._text('Geçersiz ses kaynağı.'))
            if speakers is None:
                speakers = kind == 'live' and not WINDOWS
            path = self._file if kind == 'file' else None
            if kind == 'file' and (not path or not path.is_file()):
                raise ValueError(self._text('Ses dosyasını yeniden seçin.'))
            now = datetime.now()
            self._meta = dict(id=uuid.uuid4().hex,title=path.name if path else now.strftime('Toplantı · %d.%m %H:%M'),
                              kind=kind,date=now.isoformat(timespec='seconds'),lang=lang,engine=self._engine)
            if kind == 'live':
                self._meta['source'] = source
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
                args=(path,lang,source,save,speakers,optimized),daemon=True)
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

    def _run(self, path, lang, source, save, speakers, optimized):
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
                    primary = 'Dosya' if path else ('Mikrofon' if source == 'microphone' else 'Sistem')
                    diarizer = LiveSpeakers(emit, self._speaker_warning, track=track_type,
                                            cancel=self._stop, live=path is None, fallback=primary)
                    if self._stop.is_set():
                        return
                    tracks[primary] = diarizer
                if path:
                    stream = audio.file_audio(path,self._stop,self._file_ready,self._attach)
                else:
                    self._status = 'permission'
                    stream = audio.live_audio(source,self._stop,self._ready,self._meter,self._attach)
                with closing(stream):
                    for src, buf, end, preview in stream:
                        received = True
                        if speakers and source == 'both' and src == 'Mikrofon':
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
                        self._history.save(self._meta, self._rows, self._elapsed)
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
            elif self._meta.get('source') == 'microphone':
                warning += ' ' + self._text('Toplantı metni “Mikrofon” etiketiyle devam edecek.')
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

    def history(self):
        return self._history.history()

    def read(self, key):
        try:
            return self._history.read(key)
        except ValueError as exc:
            raise ValueError(self._text('Geçersiz kayıt.')) from exc

    def remove(self, key):
        try:
            self._history.remove(key)
        except ValueError as exc:
            raise ValueError(self._text('Geçersiz kayıt.')) from exc

    def _snapshot(self, key):
        with self._lock:
            rows = self.read(key)['rows'] if key else list(self._rows)
            return rows, self._ui_language

    def _content(self,key,fmt):
        rows, language = self._snapshot(key)
        return render(rows, fmt, language)

    def copy(self,key):
        return desktop.copy(self._content(key, 'txt'))

    def export(self, key, fmt, omit_timestamps=False):
        if fmt not in ('txt', 'srt', 'pdf', 'rtf'):
            raise ValueError(self._text('Geçersiz dosya biçimi.'))
        rows, language = self._snapshot(key)
        result = self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='Duyum-'+datetime.now().strftime('%Y-%m-%d-%H%M')+'.'+fmt)
        if result:
            dest = Path(chosen(result))
            if dest.suffix.lower() != '.'+fmt:
                raise ValueError(self._text('Dosya uzantısı .{fmt} olmalı.').format(fmt=fmt))
            content = render(rows, fmt, language, omit_timestamps=omit_timestamps)
            dest.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))
            return True
        return False

    def _close(self):
        self.stop()
        if self._thread:
            self._thread.join(timeout=5)

def _check_file(api, path, lang, require_text):
    api._file = Path(path).resolve()
    api.start('file', lang, False, False, False)
    api._thread.join()
    print(json.dumps(api.state(), ensure_ascii=False), flush=True)
    sys.exit(int(bool(api._error) or (require_text and not api._rows)))


def main():
    os.umask(0o077)
    if len(sys.argv) == 5 and sys.argv[1] == '--check-file':
        # Package checks must not read or change user preferences.
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            api.set_engine(sys.argv[3])
            _check_file(api, sys.argv[2], sys.argv[4], True)
    api = Bridge()
    if len(sys.argv) == 3 and sys.argv[1] == '--check-file':
        _check_file(api, sys.argv[2], 'tr', False)
    theme = api._theme()
    win = webview.create_window('Duyum',html=api._html(),js_api=api,width=1170,height=800,min_size=MIN_SIZE,
                                background_color=THEMES[theme],text_select=True)
    api._window = win
    win.events.before_show += lambda: api._window_theme(theme)
    win.events.closed += api._close
    check = sys.argv[1:] == ['--check-window']
    rendered = threading.Event()

    def probe():
        try:
            for _ in range(100):
                if win.evaluate_js("""Boolean(document.querySelector('#root button') &&
                        typeof window.pywebview?.api?.start === 'function')"""):
                    rendered.set()
                    return
                time.sleep(.1)
        finally:
            win.destroy()

    webview.start(func=probe if check else None, gui='edgechromium' if WINDOWS else 'cocoa',
                  localization=api._localization())
    if check and not rendered.is_set():
        sys.exit(1)

if __name__ == '__main__':
    main()
