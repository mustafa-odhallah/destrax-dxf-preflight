# DESTRAX DXF Preflight — 0.2.0
A read-only, local-first DXF audit for laser fabrication. A digital pass does NOT authorize cutting.
## Quick start
Python 3.11+ (tested 3.14 on Windows). Create a virtual environment, install requirements, run:
```sh
python -m pip install -r requirements.txt
python make_demo.py
python preflight_v02.py demo.dxf --width 100 --height 100 --gap 1 --web 1
python -m unittest -v
```
Use --outer, --holes, --engrave to select three separate layers; --x and --y set sheet origin. mm only. JSON includes SHA256, handles, counts and findings. Exit 0 = DIGITAL_PASS; 1 = FAIL, REVIEW or ERROR.
## Scope
Closed straight LWPOLYLINE contours, hole containment and minimum web, part and hole spacing, engraving containment, overlapping engraving segments, invalid geometry, and bounds. LINE engravings supported. CIRCLE, ARC and bulges are approximated and always flagged REVIEW (or FAIL if other findings). INSERT, spline, ellipse, legacy POLYLINE, connected LINE/ARC cut chains, paper-space entities and unclassified layers are rejected; not silently accepted. No repair, kerf calculation, controller compatibility guarantee or production certification. No telemetry or network calls in the validator.
## Contributing
Use synthetic/minimal reproducible examples only. Do not upload client designs. Report false passes and false positives with units, parameters and expected outcome. Run tests before changes.
## Release status
Initial public release candidate. MIT licensed. Tested locally on Windows with 30 passing regression tests; external adoption is not yet verified.

## DESTRAX
Project contact: hello@destraxis.com. Brand domain: destraxis.com.
The public repository is the source of truth for code and issues.
