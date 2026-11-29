"""Read-only DXF preflight prototype. Digital checks only."""
import argparse, hashlib, json, math
from pathlib import Path
import ezdxf
from shapely.geometry import Polygon

def inspect(path, layer="CUT", width=1200, height=800, gap=0.1):
    path=Path(path)
    if not all(math.isfinite(v) and v>0 for v in (width,height,gap)):
        raise ValueError("Positive finite dimensions and gap required")
    data=path.read_bytes()
    issues=[]
    def issue(code, handle=None, detail=None):
        issues.append(dict(code=code,handle=handle,detail=detail))
    doc=ezdxf.readfile(path)
    audit=doc.audit()
    if audit.errors or audit.fixes: issue("DXF_AUDIT",detail=f"errors={len(audit.errors)}, fixes={len(audit.fixes)}")
    if doc.units!=4: issue("UNITS_NOT_MM")
    shapes=[]
    for e in doc.modelspace():
        h=e.dxf.handle
        if e.dxf.layer.casefold()!=layer.casefold():
            issue("UNCLASSIFIED_LAYER",h,e.dxf.layer); continue
        if e.dxftype()!="LWPOLYLINE":
            issue("UNSUPPORTED_ENTITY",h,e.dxftype()); continue
        if not e.closed: issue("OPEN_CONTOUR",h); continue
        if abs(e.dxf.elevation)>1e-9 or tuple(e.dxf.extrusion)!=(0,0,1):
            issue("NON_PLANAR",h); continue
        pts=list(e.get_points("xyb"))
        if any(not all(math.isfinite(v) for v in pt) for pt in pts):
            issue("NONFINITE",h); continue
        if e.has_width or any(abs(pt[2])>1e-12 for pt in pts):
            issue("UNSUPPORTED_WIDTH_OR_BULGE",h); continue
        xy=[(x,y) for x,y,b in pts]
        if len(xy)<3 or len(set(xy))!=len(xy):
            issue("DEGENERATE_VERTICES",h); continue
        poly=Polygon(xy)
        if not poly.is_valid or poly.area<=0:
            issue("INVALID_POLYGON",h); continue
        x0,y0,x1,y1=poly.bounds
        if x0<0 or y0<0 or x1>width or y1>height:
            issue("OUTSIDE_SHEET",h)
        shapes.append((h,poly))
    if not shapes: issue("NO_SUPPORTED_CONTOURS")
    for i,(h,a) in enumerate(shapes):
        for j,b in shapes[i+1:]:
            if a.intersects(b): issue("CONTOUR_INTERSECTION_OR_NESTING",h,j)
            elif a.distance(b)<gap: issue("INSUFFICIENT_GAP",h,j)
    if hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(data).digest():
        issue("INPUT_CHANGED")
    return dict(version="0.1.0-dev",status="FAIL" if issues else "DIGITAL_PASS",sha256=hashlib.sha256(data).hexdigest(),contours=len(shapes),issues=issues,physical_approved=False,scope="single-layer closed straight LWPOLYLINE outer contours only")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file"); p.add_argument("--layer",default="CUT")
    p.add_argument("--width",type=float,default=1200); p.add_argument("--height",type=float,default=800)
    p.add_argument("--gap",type=float,default=0.1)
    a=p.parse_args()
    try:
        r=inspect(a.file,a.layer,a.width,a.height,a.gap)
    except Exception as e:
        r=dict(status="ERROR",error=str(e),physical_approved=False)
    print(json.dumps(r,indent=2))
    return 0 if r["status"]=="DIGITAL_PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
