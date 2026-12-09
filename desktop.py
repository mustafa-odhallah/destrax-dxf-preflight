"""Local DXF preflight desktop UI; no machine controls or file edits."""
import hashlib, json, math, queue, threading, tempfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ezdxf
from ezdxf.path import make_path
from preflight_v03 import inspect

def preview_paths(path, expected_hash):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected_hash:
        return [],"Input changed after audit; preview suppressed."
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"preview.dxf"; f.write_bytes(data); doc=ezdxf.readfile(f)
    paths=[]; omitted=0; total=0
    for e in doc.modelspace():
        if e.dxftype() not in {"LWPOLYLINE","LINE","ARC","CIRCLE"} or len(paths)>=2000:
            omitted+=1; continue
        try:
            xy=[(float(v.x),float(v.y)) for v in make_path(e).flattening(.05,segments=8)]
            if len(xy)<2 or not all(math.isfinite(x) and math.isfinite(y) for x,y in xy) or total+len(xy)>100000:
                omitted+=1; continue
            total+=len(xy); paths.append((e.dxf.handle,e.dxf.layer,xy))
        except Exception: omitted+=1
    return paths,f"Approximate preview only; {omitted} entities omitted."

class App:
    def __init__(self,root):
        self.root=root; root.title("DESTRAX DXF Preflight 0.3"); root.geometry("1000x680")
        self.path=tk.StringVar(); self.status=tk.StringVar(value="Choose a DXF. Digital checks only; never production approval.")
        self.vars={k:tk.StringVar(value=v) for k,v in dict(outer="CUT",holes="HOLES",engrave="ENGRAVE",width="1200",height="800",gap="0.1",web="0.1",tol="0.01",x="0",y="0").items()}
        self.result=None; self.paths=[]; self.job=queue.Queue()
        bar=ttk.Frame(root,padding=10); bar.pack(fill="x")
        ttk.Entry(bar,textvariable=self.path).pack(side="left",fill="x",expand=True)
        ttk.Button(bar,text="Open DXF",command=self.choose).pack(side="left",padx=4)
        self.run=ttk.Button(bar,text="Check",command=self.start); self.run.pack(side="left")
        self.save=ttk.Button(bar,text="Save JSON",command=self.export,state="disabled"); self.save.pack(side="left",padx=4)
        params=ttk.Frame(root,padding=(10,0,10,8)); params.pack(fill="x")
        for i,(name,var) in enumerate(self.vars.items()):
            ttk.Label(params,text=name).grid(row=i//5*2,column=i%5,sticky="w")
            ttk.Entry(params,textvariable=var,width=16).grid(row=i//5*2+1,column=i%5,padx=(0,12),sticky="ew")
            params.columnconfigure(i%5,weight=1)
        ttk.Label(root,textvariable=self.status,wraplength=960,padding=10).pack(fill="x")
        split=ttk.Panedwindow(root,orient="horizontal"); split.pack(fill="both",expand=True,padx=10,pady=10)
        self.canvas=tk.Canvas(split,background="#fafafa",highlightthickness=1); split.add(self.canvas,weight=3)
        table=ttk.Frame(split); split.add(table,weight=2)
        self.tree=ttk.Treeview(table,columns=("code","handle","other"),show="headings",selectmode="browse")
        for k,w in [("code",220),("handle",70),("other",90)]:
            self.tree.heading(k,text=k); self.tree.column(k,width=w,stretch=k=="code")
        scroll=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview); self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y"); self.tree.pack(fill="both",expand=True)
        self.tree.bind("<<TreeviewSelect>>",lambda e:self.draw()); self.canvas.bind("<Configure>",lambda e:self.draw())
    def choose(self):
        p=filedialog.askopenfilename(filetypes=[("DXF","*.dxf"),("All files","*.*")])
        if p: self.path.set(p)
    def start(self):
        p=self.path.get().strip()
        if not p: messagebox.showerror("Input","Choose a DXF first."); return
        try:
            opts={k:(v.get().strip() if k in ("outer","holes","engrave") else float(v.get())) for k,v in self.vars.items()}
            opts["origin"]=(opts.pop("x"),opts.pop("y"))
        except ValueError: messagebox.showerror("Input","Invalid numeric parameter."); return
        self.result=None; self.paths=[]; self.tree.delete(*self.tree.get_children()); self.draw()
        self.run.configure(state="disabled"); self.save.configure(state="disabled"); self.status.set("Checking…")
        def work():
            try:
                r=inspect(p,**opts)
                try: paths,note=preview_paths(p,r["sha256"])
                except Exception as ex: paths,note=[],f"Preview unavailable: {ex}"
                self.job.put((r,paths,note))
            except Exception as ex: self.job.put((None,[],str(ex)))
        threading.Thread(target=work,daemon=True).start(); self.root.after(50,self.poll)
    def poll(self):
        try: r,paths,note=self.job.get_nowait()
        except queue.Empty: self.root.after(50,self.poll); return
        self.run.configure(state="normal")
        if r is None: self.status.set("ERROR: "+note); return
        self.result=r; self.paths=paths
        for i in r["issues"]: self.tree.insert("", "end",values=(i["code"],i["handle"] or "",i["other"] or ""))
        self.status.set(f'{r["status"]} | {len(r["issues"])} findings | {r["counts"]} | {note} | NOT manufacturing approval')
        self.save.configure(state="normal"); self.draw()
    def draw(self):
        c=self.canvas; c.delete("all")
        if not self.paths: return
        allxy=[q for _,_,xy in self.paths for q in xy]; xs,ys=zip(*allxy)
        xmin,xmax,ymin,ymax=min(xs),max(xs),min(ys),max(ys)
        scale=min(max(c.winfo_width()-24,1)/max(xmax-xmin,1e-9),max(c.winfo_height()-24,1)/max(ymax-ymin,1e-9))
        flagged={str(i[k]) for i in self.result["issues"] for k in ("handle","other") if i[k] is not None}
        selected=set()
        if self.tree.selection(): selected=set(map(str,self.tree.item(self.tree.selection()[0],"values")[1:]))
        for handle,layer,xy in self.paths:
            coords=[v for x,y in xy for v in (12+(x-xmin)*scale,12+(ymax-y)*scale)]
            c.create_line(*coords,fill="#d97706" if handle in selected else "#b91c1c" if handle in flagged else "#475569",width=3 if handle in selected else 1)
    def export(self):
        if self.result is None: return
        p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
        if not p: return
        try:
            if Path(p).suffix.lower()!=".json": raise ValueError("Choose a .json output.")
            with open(p,"x",encoding="utf8") as out: json.dump(self.result,out,indent=2)
        except Exception as ex: messagebox.showerror("Save",str(ex))

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
