# DESTRAX DXF Preflight — 0.3.0
Read-only, local-first DXF auditing for laser fabrication. DIGITAL_PASS never authorizes cutting.

## Quick start
Python 3.11+; use a virtual environment.
```sh
python -m pip install -r requirements.txt
python make_demo.py
python preflight_v03.py demo.dxf --width 100 --height 100 --gap 1 --web 1
python desktop.py
python -m unittest -v
```
The desktop UI uses Tkinter (install the OS Tk package if absent). Open a DXF, set layer names and sheet dimensions, click Check, select a finding to highlight its entity, and optionally save a new JSON report. The preview is approximate and may omit entities; it is not a CAD viewer or machine controller.

## Scope
Closed straight LWPOLYLINE contours; holes, web and spacing; engraving containment and overlap; units, bounds, hidden/frozen layers, invisible entities and nonzero thickness. LINE engravings supported. Curves are always REVIEW (or FAIL when other findings exist). INSERT, spline, ellipse, legacy POLYLINE, connected LINE/ARC cut chains, paperspace and unknown layers are explicitly rejected. Input is audited from a temporary byte snapshot; SHA256 and parameter values are recorded. The source is not edited.
Exit 0 DIGITAL_PASS; exit 1 FAIL, REVIEW or ERROR. No automatic repair or physical certification.

## Changes in 0.3
- Added hidden/frozen and invisible entity checks and nonzero thickness check.
- Snapshot hashing and audit parameters in JSON.
- Added desktop UI and approximate highlighted preview.
- Added regression cases and desktop smoke test.

## Contributing
Use synthetic/minimal reproducible examples. Do not submit customer artwork or confidential files. [Pilot feedback](https://github.com/mustafa-odhallah/destrax-dxf-preflight/issues/1). External adoption not yet established.
MIT license. Project contact: hello@destraxis.com. Brand domain: destraxis.com.

Local Windows verification: 62 automated unit tests (including 20 v0.2 cases rerun against v0.3) and desktop smoke test passed. See Actions for current cloud test status.
