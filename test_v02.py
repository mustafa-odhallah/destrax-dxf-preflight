import tempfile, unittest
from pathlib import Path
import ezdxf
from preflight_v02 import inspect
class Tests(unittest.TestCase):
    def run_case(self,fn,units=4):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.dxf"; d=ezdxf.new(); d.units=units
            for layer in ("CUT","HOLES","ENGRAVE"): d.layers.new(layer)
            fn(d.modelspace()); d.saveas(p); before=p.read_bytes()
            r=inspect(p,width=100,height=100,gap=1,web=1)
            self.assertEqual(before,p.read_bytes()); self.assertFalse(r["physical_approved"])
            return r
    def rect(self,m,x=10,y=10,w=20,h=20,layer="CUT",closed=True):
        return m.add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=closed,dxfattribs={"layer":layer})
    def hole(self,m,x=15,y=15,w=4,h=4): return self.rect(m,x,y,w,h,"HOLES")
    def line(self,m,a=(12,12),b=(14,14)): return m.add_line(a,b,dxfattribs={"layer":"ENGRAVE"})
    def code(self,fn,c,units=4): self.assertIn(c,[i["code"] for i in self.run_case(fn,units)["issues"]])
    def test_good(self): self.assertEqual(self.run_case(lambda m:(self.rect(m),self.hole(m),self.line(m)))["status"],"DIGITAL_PASS")
    def test_hole_outside(self): self.code(lambda m:(self.rect(m),self.hole(m,40)),"HOLE_OWNER")
    def test_web(self): self.code(lambda m:(self.rect(m),self.hole(m,10.5)),"INSUFFICIENT_WEB")
    def test_hole_overlap(self): self.code(lambda m:(self.rect(m),self.hole(m),self.hole(m,16)),"HOLE_INTERSECTION")
    def test_hole_gap(self): self.code(lambda m:(self.rect(m),self.hole(m),self.hole(m,19.5)),"HOLE_GAP")
    def test_engrave_hole(self): self.code(lambda m:(self.rect(m),self.hole(m),self.line(m,(14,16),(20,16))),"ENGRAVE_OUTSIDE_MATERIAL")
    def test_engrave_out(self): self.code(lambda m:(self.rect(m),self.line(m,(0,0),(20,20))),"ENGRAVE_OUTSIDE_MATERIAL")
    def test_duplicate(self): self.code(lambda m:(self.rect(m),self.rect(m)),"OUTER_INTERSECTION_OR_NESTING")
    def test_gap(self): self.code(lambda m:(self.rect(m),self.rect(m,30.5)),"INSUFFICIENT_PART_GAP")
    def test_open(self): self.code(lambda m:self.rect(m,closed=False),"OPEN_CONTOUR")
    def test_bounds(self): self.code(lambda m:self.rect(m,90),"OUTSIDE_SHEET")
    def test_units(self): self.code(self.rect,"UNITS_NOT_MM",1)
    def test_circle(self): self.assertEqual(self.run_case(lambda m:(self.rect(m),m.add_circle((20,20),2,dxfattribs={"layer":"HOLES"})))["status"],"REVIEW")
    def test_arc(self): self.code(lambda m:(self.rect(m),m.add_arc((20,20),2,0,90,dxfattribs={"layer":"ENGRAVE"})),"CURVE_APPROXIMATION_REVIEW")
    def test_bulge(self):
        def f(m): self.rect(m).set_points([(10,10,.2),(30,10,0),(30,30,0),(10,30,0)],format="xyb")
        self.code(f,"CURVE_APPROXIMATION_REVIEW")
    def test_unclassified(self): self.code(lambda m:(self.rect(m),m.add_line((1,1),(2,2))),"UNCLASSIFIED_LAYER")
    def test_unsupported(self): self.code(lambda m:(self.rect(m),m.add_text("x",dxfattribs={"layer":"CUT"})),"UNSUPPORTED_ENTITY")
    def test_engrave_overlap(self): self.code(lambda m:(self.rect(m),self.line(m),self.line(m)),"ENGRAVE_OVERLAP")
    def test_empty(self): self.code(lambda m:None,"NO_OUTER_CONTOURS")
    def test_self_intersection(self): self.code(lambda m:m.add_lwpolyline([(10,10),(30,30),(10,30),(30,10)],close=True,dxfattribs={"layer":"CUT"}),"SELF_INTERSECTION")
if __name__=="__main__": unittest.main()
