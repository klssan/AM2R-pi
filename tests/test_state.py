import unittest,tempfile,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from state import *
class StateTests(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            a=profile(td,'Klaus');b=profile(td,'Anton')
            (a/'.config'/'save1').write_bytes(b'K')
            self.assertEqual(snapshot(b),{})
            self.assertEqual(snapshot(a),{'save1':b'K'})
            with self.assertRaises(ValueError): profile(td,'../x')
    def test_backups(self):
        with tempfile.TemporaryDirectory() as td:
            for i in range(12): backup(td,'Annika',{'AM2R/save1':bytes([i])})
            p=Path(td)/'backups'/'Annika'
            self.assertEqual(len(list(p.glob('*.zip'))),10)
            self.assertIsNone(backup(td,'Annika',{'AM2R/save1':bytes([11])}))
            self.assertEqual(len(list(p.glob('*.zip'))),10)
    def test_apk_import(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'source.apk'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('lib/armeabi-v7a/libyoyo.so',b'fake')
                z.writestr('assets/game.droid',b'fake')
            self.assertTrue(valid_apk(p));self.assertTrue(install_apk(td,p).exists())
            p.unlink();self.assertTrue(install_apk(td,p).exists())
    def test_reject_arm64(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.apk'
            with zipfile.ZipFile(p,'w') as z:z.writestr('lib/arm64-v8a/libyoyo.so',b'fake')
            self.assertFalse(valid_apk(p))
if __name__=='__main__':unittest.main()
