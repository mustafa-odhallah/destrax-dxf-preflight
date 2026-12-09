import tkinter as tk, tempfile, time
from pathlib import Path
import ezdxf
from desktop import App
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/"demo.dxf"; d=ezdxf.new(); d.units=4; d.layers.new("CUT")
    d.modelspace().add_lwpolyline([(1,1),(10,1),(10,10),(1,10)],close=True,dxfattribs={"layer":"CUT"})
    d.modelspace().add_lwpolyline([(5,5),(15,5),(15,15),(5,15)],close=True,dxfattribs={"layer":"CUT"})
    d.saveas(p); before=p.read_bytes()
    root=tk.Tk(); app=App(root); root.update(); app.path.set(str(p)); app.start()
    deadline=time.monotonic()+20
    while app.result is None and time.monotonic()<deadline:
        root.update(); time.sleep(.03)
    assert app.result is not None, app.status.get()
    assert app.result["status"]=="FAIL"
    assert len(app.tree.get_children())>=1 and len(app.canvas.find_all())>=2
    assert before==p.read_bytes()
    root.destroy()
print("GUI_SMOKE_PASS: DXF loaded, overlap detected, result table and preview populated, source unchanged")
