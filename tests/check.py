import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from app import Bridge, app_version, render, stamp, TYPES
from webview.util import parse_file_type

class LocalTests(unittest.TestCase):
    def test_version(self):
        with patch.dict('os.environ', DUYUM_VERSION='2.7.18'):
            self.assertEqual(app_version(), '2.7.18')
            with patch('sys.frozen', True, create=True), patch('Foundation.NSBundle') as bundle:
                info = bundle.mainBundle.return_value.objectForInfoDictionaryKey_
                info.return_value = '2.7.19'
                self.assertEqual(app_version(), '2.7.19')
                info.assert_called_once_with('CFBundleShortVersionString')

    def test_rich_text(self):
        import AppKit as A
        rows = [dict(src='Kişi 1', start=8, text='İğne {örnek} \\ çizgi'),
                dict(src='Sen', start=12, text='Teşekkürler.')]
        raw = render(rows, 'rtf', 'en')
        data = A.NSData.dataWithBytes_length_(raw, len(raw))
        doc, _ = A.NSAttributedString.alloc().initWithRTF_documentAttributes_(data, None)
        text = str(doc.string())
        self.assertIn('00:00:08', text)
        self.assertIn(rows[0]['text'], text)
        def attrs(label):
            return doc.attributesAtIndex_effectiveRange_(text.index(label), None)[0]
        speaker, me, body = attrs('Speaker 1'), attrs('You'), attrs('İğne')
        for style in (speaker, me, body):
            self.assertEqual(style[A.NSFontAttributeName].pointSize(), 11)
        self.assertIn('Bold', speaker[A.NSFontAttributeName].fontName())
        self.assertNotIn('Bold', body[A.NSFontAttributeName].fontName())
        self.assertNotEqual(speaker[A.NSForegroundColorAttributeName], me[A.NSForegroundColorAttributeName])
        self.assertGreater(body[A.NSParagraphStyleAttributeName].paragraphSpacing(), 0)

    def test_multi_page_pdf(self):
        import Quartz as Q
        rows = [dict(src='Kişi 2', start=i, text=f'Satır {i:03d}') for i in range(35)]
        rows.append(dict(src='Sen', start=40, text=' '.join(f'uzun{i:04d}' for i in range(1250))))
        rows.append(dict(src='Dosya', start=99, text='Son satır.'))
        raw = render(rows, 'pdf')
        doc = Q.PDFDocument.alloc().initWithData_(Q.NSData.dataWithBytes_length_(raw, len(raw)))
        self.assertGreater(doc.pageCount(), 3)
        text = str(doc.string())
        self.assertEqual(text.count('Kişi 2'), 35)
        self.assertEqual(text.count('uzun'), 1250)
        self.assertIn('uzun1249', text)
        self.assertIn('00:01:39', text)
        self.assertIn('Son satır.', text)
        self.assertNotIn('Dosya', text)

    def test_mac_audio_sources(self):
        import io
        import struct
        import threading
        from platforms.macos import capture
        for source, flags in [('system', []), ('both', ['--mic']), ('microphone', ['--mic-only'])]:
            with self.subTest(source=source), patch('platforms.macos.capture.subprocess.Popen') as start:
                proc = start.return_value.__enter__.return_value
                stop = threading.Event()
                proc.stdout = io.BytesIO(struct.pack('<IIQf', int(source != 'system'), 1, 100, .5))
                stream = capture.live_audio(source, stop, Mock(), lambda _: stop.set(), Mock())
                packets = list(stream)
                self.assertEqual(start.call_args.args[0], [str(capture.CAPTURE), *flags])
                self.assertEqual(packets[0][0], 'Sistem' if source == 'system' else 'Mikrofon')

    def test_export_without_timestamps(self):
        import AppKit as A
        import Quartz as Q
        rows = [dict(src='Dosya', start=5, end=7, text='İlk satır.'),
                dict(src='Kişi 1', start=8, end=10, text='Toplantı 09:30’da.')]
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            api._window = Mock()
            api._rows = rows
            key = 'f'*32
            api._history.save(dict(id=key), rows, 10)
            for item in (None, key):
                for fmt in ('txt', 'rtf', 'pdf'):
                    dest = Path(folder) / ('sample.' + fmt)
                    api._window.create_file_dialog.return_value = [str(dest)]
                    self.assertTrue(api.export(item, fmt, True))
                    raw = dest.read_bytes()
                    if fmt == 'txt':
                        text = raw.decode('utf-8')
                        self.assertEqual(text, 'Dosya · İlk satır.\nKişi 1 · Toplantı 09:30’da.')
                    elif fmt == 'rtf':
                        data = A.NSData.dataWithBytes_length_(raw, len(raw))
                        doc, _ = A.NSAttributedString.alloc().initWithRTF_documentAttributes_(data, None)
                        text = str(doc.string())
                        self.assertTrue(text.startswith('İlk satır.'))
                        attrs = doc.attributesAtIndex_effectiveRange_(text.index('Kişi 1'), None)[0]
                        self.assertIn('Bold', attrs[A.NSFontAttributeName].fontName())
                    else:
                        data = Q.NSData.dataWithBytes_length_(raw, len(raw))
                        text = str(Q.PDFDocument.alloc().initWithData_(data).string())
                    self.assertNotIn('00:00:', text)
                    self.assertIn('09:30', text)
                    self.assertIn('Kişi 1', text)
                self.assertIn('[00:00:05]', api._content(item, 'txt'))
            self.assertEqual(api.read(key)['rows'], rows)
        with self.assertRaisesRegex(ValueError, 'SRT requires timestamps'):
            render(rows, 'srt', 'en', omit_timestamps=True)

    def test_export_dialog(self):
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            api._window = Mock()
            picker = api._window.create_file_dialog
            api._rows = [dict(src='Sen', start=0, end=1, text='Örnek')]
            picker.return_value = None
            with patch('app.render') as renderer:
                self.assertFalse(api.export(None, 'pdf'))
                renderer.assert_not_called()
            for fmt, prefix in [('pdf', b'%PDF'), ('rtf', b'{\\rtf'), ('txt', b'['), ('srt', b'1\n')]:
                path = Path(folder) / ('example.' + fmt)
                picker.return_value = [str(path)]
                self.assertTrue(api.export(None, fmt))
                self.assertTrue(path.read_bytes().startswith(prefix))
                self.assertTrue(picker.call_args.kwargs['save_filename'].endswith('.' + fmt))
            self.assertRaises(ValueError, api.export, None, 'pdf')
            self.assertRaises(ValueError, api.export, None, 'html')

    def test_srt(self):
        line=dict(src='Sistem',start=8.5,end=11.02,text='Örnek')
        self.assertEqual(render([line],'srt'),'1\n00:00:08,500 --> 00:00:11,020\nÖrnek\n')
        self.assertEqual(stamp(3599.9999,True),'01:00:00,000')
        self.assertIn('*.wav',parse_file_type(TYPES)[1])

    def test_interface_language(self):
        with TemporaryDirectory() as folder:
            target = Path(folder) / 'Duyum'
            api = Bridge(target)
            self.assertEqual(api._ui_language, 'tr')
            api.set_ui_language('en')
            reopened = Bridge(target)
            self.assertEqual(reopened._ui_language, 'en')
            with self.assertRaisesRegex(ValueError, 'Invalid interface language'):
                reopened.set_ui_language('invalid')
            self.assertEqual(Bridge(target)._ui_language, 'en')
            self.assertEqual(reopened.history(), [])
            self.assertEqual(reopened._localization()['global.saveFile'], 'Export')
            reopened.set_ui_language('tr')
            self.assertEqual(Bridge(target)._ui_language, 'tr')
            (target / '.ui-language').write_bytes(b'\\xff')
            self.assertEqual(Bridge(target)._ui_language, 'tr')

    def test_localized_transcript(self):
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            api._rows = [dict(src=label, start=i, end=i+1, text='Örnek')
                         for i, label in enumerate(('Kişi 2', 'Sen', 'Sistem', 'Mikrofon', 'Dosya'))]
            original = api._content(None, 'txt')
            api.set_ui_language('en')
            for label in ('Speaker 2', 'You', 'System', 'Microphone', 'File'):
                self.assertIn(label + ' · Örnek', api._content(None, 'txt'))
            subtitles = api._content(None, 'srt')
            self.assertIn('Speaker 2 · Örnek', subtitles)
            self.assertIn('You · Örnek', subtitles)
            self.assertNotIn('File ·', subtitles)
            self.assertEqual(api.state()['rows'][0]['src'], 'Kişi 2')
            api.set_ui_language('tr')
            self.assertEqual(api._content(None, 'txt'), original)

    def test_localized_messages(self):
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            api._error = 'Sistem sesi alınamadı. macOS'
            api._speaker_warning('Sortformer yüklenemedi.')
            messages = api.set_ui_language('en')
            self.assertEqual(messages['warning'], api.state()['warning'])
            self.assertEqual(api.state()['error'], 'Could not capture system audio. macOS')
            self.assertIn('Could not load Sortformer.', api.state()['warning'])
            self.assertIn('“System”', api.state()['warning'])
            with self.assertRaisesRegex(ValueError, 'select the audio file'):
                api.start('file', 'tr', False, False)
            api.set_ui_language('tr')
            self.assertIn('“Sistem”', api.state()['warning'])
            self.assertEqual(api.state()['error'], api._error)

    def test_theme(self):
        with TemporaryDirectory() as folder:
            api = Bridge(Path(folder))
            self.assertEqual(api._theme(), 'light')
            for name in ('dark', 'dim', 'light'):
                api.set_theme(name)
                self.assertEqual(Bridge(Path(folder))._theme(), name)
            self.assertRaises(ValueError, api.set_theme, 'invalid')
            self.assertEqual(api.history(), [])

    @patch('platforms.macos.desktop.subprocess.run')
    def test_history_folder(self, run):
        with TemporaryDirectory() as folder:
            target = Path(folder) / 'Duyum'
            api = Bridge(target)
            api.open_history_folder()
            self.assertTrue(target.is_dir())
            run.assert_called_once_with(['/usr/bin/open', target], check=True)
            self.assertRaises(TypeError, api.open_history_folder, '/')

    def test_memory(self):
        self.assertGreater(Bridge().memory_bytes(), 0)

    def test_storage(self):
        with TemporaryDirectory() as folder:
            api=Bridge(Path(folder))
            self.assertRaises(ValueError,api.read,'../bad')
            self.assertEqual(api.history(),[])
            self.assertRaises(ValueError,api.start,'file','tr',False,False)
            self.assertRaises(ValueError,api.start,'live','unknown',False,False)

if __name__=='__main__':
    unittest.main()
