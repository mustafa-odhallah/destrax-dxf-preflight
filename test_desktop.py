import unittest, tempfile, hashlib
from pathlib import Path
import ezdxf
from desktop import preview_paths
class PreviewTests(unittest.TestCase):
    def test_preview_and_hash(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"sample.dxf"; d=ezdxf.new(); d.modelspace().add_line((0,0),(1,1)); d.saveas(p)
            h=hashlib.sha256(p.read_bytes()).hexdigest()
            paths,note=preview_paths(p,h); self.assertEqual(len(paths),1)
            paths,note=preview_paths(p,"bad"); self.assertFalse(paths)
    def test_unsupported_omitted(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"sample.dxf"; d=ezdxf.new(); d.modelspace().add_text("hello"); d.saveas(p)
            paths,note=preview_paths(p,hashlib.sha256(p.read_bytes()).hexdigest()); self.assertFalse(paths); self.assertIn("1 entities omitted",note)
