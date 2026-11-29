import ezdxf
from pathlib import Path
d=ezdxf.new(); d.units=4
for name in ("CUT","HOLES","ENGRAVE"): d.layers.new(name)
m=d.modelspace()
for layer,pts in [("CUT",[(10,10),(40,10),(40,40),(10,40)]),("HOLES",[(20,20),(25,20),(25,25),(20,25)])]:
    m.add_lwpolyline(pts,close=True,dxfattribs={"layer":layer})
m.add_line((12,12),(18,18),dxfattribs={"layer":"ENGRAVE"})
p=Path("demo.dxf")
if p.exists(): raise SystemExit("demo.dxf exists; not overwritten")
d.saveas(p)
