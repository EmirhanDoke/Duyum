import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app import Bridge, render, stamp, TYPES
from webview.util import parse_file_type

class LocalTests(unittest.TestCase):
    def test_srt(self):
        line=dict(src='Sistem',start=8.5,end=11.02,text='Örnek')
        self.assertEqual(render([line],'srt'),'1\n00:00:08,500 --> 00:00:11,020\nÖrnek\n')
        self.assertEqual(stamp(3599.9999,True),'01:00:00,000')
        self.assertIn('*.wav',parse_file_type(TYPES)[1])

    def test_storage(self):
        with TemporaryDirectory() as folder:
            api=Bridge(Path(folder))
            self.assertRaises(ValueError,api.read,'../bad')
            self.assertEqual(api.history(),[])
            self.assertRaises(ValueError,api.start,'file','tr',False,False)
            self.assertRaises(ValueError,api.start,'live','unknown',False,False)

if __name__=='__main__':
    unittest.main()
