"""Run with python blender/tests/test_build_workspace.py from a checkout."""
from pathlib import Path
import sys
import subprocess
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import build_workspace as workspace


class CleanupTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform=='win32','Windows directory handles')
    def test_delayed_release(self):
        with workspace.build_workspace() as tmp:
            process=subprocess.Popen([sys.executable,'-c',
                'import time;print("ready",flush=True);time.sleep(.35)'],
                cwd=tmp,stdout=subprocess.PIPE,text=True)
            self.assertEqual(process.stdout.readline().strip(),'ready')
            self.assertIsNone(process.poll())
        process.wait(timeout=4)
        process.stdout.close()
        self.assertFalse(Path(tmp).exists())

    def test_build_error_survives_cleanup(self):
        error=PermissionError('sharing violation')
        error.winerror=32
        real=workspace.shutil.rmtree
        with patch.object(workspace.time,'sleep'),patch.object(workspace.shutil,'rmtree',side_effect=error):
            try:
                with self.assertWarns(UserWarning),self.assertRaisesRegex(RuntimeError,'compile failed'):
                    with workspace.build_workspace() as tmp:
                        raise RuntimeError('compile failed')
            finally:
                real(tmp)


if __name__=='__main__':unittest.main()
