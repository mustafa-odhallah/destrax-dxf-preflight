"""DXF preflight: read-only, conservative digital geometry checks."""
import argparse, hashlib, json, math, tempfile
from pathlib import Path
import ezdxf
from ezdxf.path import make_path
from shapely.geometry import Polygon, LineString, box
from shapely.strtree import STRtree

VERSION="0.3.0"
def inspect(path, outer="CUT", holes="HOLES", engrave="ENGRAVE", width=1200, height=800, gap=.1, web=.1, tol=.01, origin=(0,0)):
    path=Path(path)
    if not all(math.isfinite(x) and x>0 for x in (width,height,gap,web,tol)) or not all(math.isfinite(x) for x in origin):
        raise ValueError("Invalid dimensions or tolerances")
    if tol*2>=min(gap,web): raise ValueError("Curve tolerance must be less than half minimum clearance")
    layers={outer.casefold():"outer",holes.casefold():"holes",engrave.casefold():"engrave"}
    if len(layers)!=3: raise ValueError("Layer names must be distinct")
    data=path.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    issues=[]
    def issue(code,h=None,other=None): issues.append(dict(code=code,handle=h,other=other))
    with tempfile.TemporaryDirectory() as folder:
        snapshot=Path(folder)/"input.dxf"
        snapshot.write_bytes(data)
        doc=ezdxf.readfile(snapshot)
    audit=doc.audit()
    if audit.errors or audit.fixes: issue("DXF_AUDIT")
    if doc.units!=4: issue("UNITS_NOT_MM")
    if any(True for layout in doc.layouts if layout.name!="Model" for e in layout): issue("PAPERSPACE_ENTITIES")
    groups={k:[] for k in layers.values()}
    sheet=box(origin[0],origin[1],origin[0]+width,origin[1]+height)
    for e in doc.modelspace():
        h=e.dxf.handle; typ=e.dxftype(); role=layers.get(e.dxf.layer.casefold())
        if e.dxf.get("invisible", 0): issue("INVISIBLE_ENTITY",h)
        if e.dxf.is_supported("thickness") and abs(e.dxf.get("thickness",0))>1e-9: issue("NONZERO_THICKNESS",h)
        layer_def=doc.layers.get(e.dxf.layer) if e.dxf.layer in doc.layers else None
        if layer_def is not None and (layer_def.is_off() or layer_def.is_frozen()): issue("HIDDEN_LAYER",h)
        if not role: issue("UNCLASSIFIED_LAYER",h); continue
        if typ not in {"LWPOLYLINE","CIRCLE","ARC","LINE"}: issue("UNSUPPORTED_ENTITY",h,typ); continue
        if e.dxf.hasattr("extrusion") and tuple(e.dxf.extrusion)!=(0,0,1): issue("NON_PLANAR",h); continue
        if typ=="LWPOLYLINE" and (e.has_width or abs(e.dxf.elevation)>1e-9): issue("WIDTH_OR_ELEVATION",h); continue
        curved=typ in {"CIRCLE","ARC"} or (typ=="LWPOLYLINE" and e.has_arc)
        try:
            # Exact linear paths; curves approximated via ezdxf path flattening.
            # Arc-to-Bezier conversion introduces additional error: flag curves for review.
            if typ=="LWPOLYLINE" and not curved:
                pts=[(x,y,0) for x,y in e.get_points("xy")]
                if e.closed and pts: pts.append(pts[0])
                closed=e.closed
            else:
                p=make_path(e); pts=list(p.flattening(tol,segments=8)); closed=p.is_closed
            if any(not all(math.isfinite(v) for v in q) or abs(q[2])>1e-9 for q in pts):
                issue("NON_PLANAR_OR_NONFINITE",h); continue
            xy=[(q[0],q[1]) for q in pts]
            if len(xy)<2 or any(a==b for a,b in zip(xy,xy[1:])):
                issue("DEGENERATE_SEGMENT",h); continue
            if role!="engrave" and not closed: issue("OPEN_CONTOUR",h); continue
            if closed and xy[0]!=xy[-1]: xy.append(xy[0])
            line=LineString(xy)
            if not line.is_simple: issue("SELF_INTERSECTION",h); continue
            g=Polygon(xy) if role!="engrave" else line
            if not g.is_valid or g.is_empty or (role!="engrave" and g.area<=0):
                issue("INVALID_GEOMETRY",h); continue
            if not sheet.covers(g): issue("OUTSIDE_SHEET",h)
            if curved: issue("CURVE_APPROXIMATION_REVIEW",h)
            groups[role].append((h,g))
        except (ValueError,TypeError,ArithmeticError) as exc: issue("GEOMETRY_ERROR",h,str(exc))
    if not groups["outer"]: issue("NO_OUTER_CONTOURS")
    def nearby_pairs(items, distance):
        if not items: return
        geoms=[g for _,g in items]; tree=STRtree(geoms)
        for i,(h,g) in enumerate(items):
            for j in tree.query(g.buffer(distance)):
                j=int(j)
                if j>i: yield h,g,*items[j]
    for h,a,k,b in nearby_pairs(groups["outer"],gap):
        if a.intersects(b): issue("OUTER_INTERSECTION_OR_NESTING",h,k)
        elif a.distance(b)<gap: issue("INSUFFICIENT_PART_GAP",h,k)
    owners={h:[] for h,_ in groups["outer"]}
    for h,g in groups["holes"]:
        matches=[(k,a) for k,a in groups["outer"] if a.contains(g) and not a.boundary.intersects(g)]
        if len(matches)!=1: issue("HOLE_OWNER",h); continue
        k,a=matches[0]; owners[k].append((h,g))
        if a.boundary.distance(g)<web: issue("INSUFFICIENT_WEB",h,k)
    for k,items in owners.items():
        for h,a,j,b in nearby_pairs(items,web):
            if a.intersects(b): issue("HOLE_INTERSECTION",h,j)
            elif a.distance(b)<web: issue("HOLE_GAP",h,j)
    for h,g in groups["engrave"]:
        matches=[k for k,a in groups["outer"] if a.covers(g) and not any(b.intersects(g) for _,b in owners[k])]
        if len(matches)!=1: issue("ENGRAVE_OUTSIDE_MATERIAL",h)
    for h,a,k,b in nearby_pairs(groups["engrave"],tol):
        if a.intersection(b).length>1e-9: issue("ENGRAVE_OVERLAP",h,k)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: issue("INPUT_CHANGED")
    return dict(version=VERSION,parameters=dict(outer=outer,holes=holes,engrave=engrave,width=width,height=height,gap=gap,web=web,tol=tol,origin=list(origin)),status="FAIL" if any(i["code"]!="CURVE_APPROXIMATION_REVIEW" for i in issues) else ("REVIEW" if issues else "DIGITAL_PASS"),sha256=digest,counts={k:len(v) for k,v in groups.items()},issues=issues,physical_approved=False)
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("file")
    for k,v in dict(outer="CUT",holes="HOLES",engrave="ENGRAVE").items(): p.add_argument("--"+k,default=v)
    for k,v in dict(width=1200,height=800,gap=.1,web=.1,tol=.01,x=0,y=0).items(): p.add_argument("--"+k,type=float,default=v)
    a=vars(p.parse_args()); a["path"]=a.pop("file"); a["origin"]=(a.pop("x"),a.pop("y"))
    try: result=inspect(**a)
    except Exception as exc: result=dict(status="ERROR",error=str(exc),physical_approved=False)
    print(json.dumps(result,indent=2)); return 0 if result["status"]=="DIGITAL_PASS" else 1
if __name__=="__main__": raise SystemExit(main())
