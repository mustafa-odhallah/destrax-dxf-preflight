import tempfile, unittest
from pathlib import Path
import ezdxf
from preflight import inspect

class PreflightTests(unittest.TestCase):
    def check(self, setup, units=4):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"synthetic.dxf"
            d=ezdxf.new(); d.units=units; d.layers.new("CUT"); setup(d.modelspace()); d.saveas(p)
            before=p.read_bytes()
            result=inspect(p,width=100,height=100,gap=1)
            self.assertEqual(before,p.read_bytes())
            self.assertFalse(result["physical_approved"])
            return result
    def rect(self,m,x=1,y=1,closed=True):
        return m.add_lwpolyline([(x,y),(x+10,y),(x+10,y+10),(x,y+10)],close=closed,dxfattribs={"layer":"CUT"})
    def test_valid(self):
        self.assertEqual(self.check(lambda m:(self.rect(m),self.rect(m,20)))["status"],"DIGITAL_PASS")
    def test_open(self):
        self.assertIn("OPEN_CONTOUR",[i["code"] for i in self.check(lambda m:self.rect(m,closed=False))["issues"]])
    def test_overlap(self):
        self.assertIn("CONTOUR_INTERSECTION_OR_NESTING",[i["code"] for i in self.check(lambda m:(self.rect(m),self.rect(m,5)))["issues"]])
    def test_gap(self):
        self.assertIn("INSUFFICIENT_GAP",[i["code"] for i in self.check(lambda m:(self.rect(m),self.rect(m,11.5)))["issues"]])
    def test_bounds(self):
        self.assertIn("OUTSIDE_SHEET",[i["code"] for i in self.check(lambda m:self.rect(m,95))["issues"]])
    def test_units(self):
        self.assertIn("UNITS_NOT_MM",[i["code"] for i in self.check(self.rect,units=1)["issues"]])
    def test_unsupported(self):
        self.assertIn("UNSUPPORTED_ENTITY",[i["code"] for i in self.check(lambda m:m.add_circle((5,5),2,dxfattribs={"layer":"CUT"}))["issues"]])
    def test_empty(self):
        self.assertEqual(self.check(lambda m:None)["status"],"FAIL")
    def test_bulge(self):
        def setup(m):
            e=self.rect(m); e.set_points([(1,1,1),(11,1,0),(11,11,0),(1,11,0)],format="xyb")
        self.assertIn("UNSUPPORTED_WIDTH_OR_BULGE",[i["code"] for i in self.check(setup)["issues"]])
    def test_wrong_layer(self):
        self.assertIn("UNCLASSIFIED_LAYER",[i["code"] for i in self.check(lambda m:m.add_line((0,0),(1,1)))["issues"]])

if __name__=="__main__": unittest.main()
