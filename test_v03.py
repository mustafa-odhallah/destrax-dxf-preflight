import tempfile, unittest
from pathlib import Path
import ezdxf
from preflight_v03 import inspect

class Hardening(unittest.TestCase):
    def case(self,change=lambda d,e:None):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"input.dxf"
            d=ezdxf.new(); d.units=4; d.layers.new("CUT")
            e=d.modelspace().add_lwpolyline([(10,10),(30,10),(30,30),(10,30)],close=True,dxfattribs={"layer":"CUT"})
            change(d,e); d.saveas(p); old=p.read_bytes()
            r=inspect(p,width=100,height=100,gap=1,web=1)
            self.assertEqual(old,p.read_bytes()); self.assertFalse(r["physical_approved"])
            return r
    def finding(self,change,code):
        r=self.case(change)
        self.assertEqual(r["status"],"FAIL")
        self.assertIn(code,[i["code"] for i in r["issues"]])
    def test_valid(self):
        r=self.case(); self.assertEqual(r["status"],"DIGITAL_PASS")
        self.assertEqual(r["parameters"]["gap"],1)
    def test_hidden(self): self.finding(lambda d,e:d.layers.get("CUT").off(),"HIDDEN_LAYER")
    def test_frozen(self): self.finding(lambda d,e:d.layers.get("CUT").freeze(),"HIDDEN_LAYER")
    def test_invisible(self): self.finding(lambda d,e:setattr(e.dxf,"invisible",1),"INVISIBLE_ENTITY")
    def test_thickness(self): self.finding(lambda d,e:setattr(e.dxf,"thickness",1),"NONZERO_THICKNESS")
    def test_block(self):
        def f(d,e):
            d.blocks.new("PART"); d.modelspace().add_blockref("PART",(0,0),dxfattribs={"layer":"CUT"})
        self.finding(f,"UNSUPPORTED_ENTITY")
    def test_paperspace(self): self.finding(lambda d,e:d.layout().add_line((0,0),(1,1)),"PAPERSPACE_ENTITIES")
    def test_bulge_review(self):
        def f(d,e): e.set_points([(10,10,.2),(30,10,0),(30,30,0),(10,30,0)],format="xyb")
        self.assertEqual(self.case(f)["status"],"REVIEW")
    def test_nonplanar(self): self.finding(lambda d,e:setattr(e.dxf,"elevation",3),"WIDTH_OR_ELEVATION")
    def test_parameters(self):
        with self.assertRaises(ValueError): inspect("absent.dxf",gap=float("nan"))
if __name__=="__main__": unittest.main()
