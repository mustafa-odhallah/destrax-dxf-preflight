# Validation and limitations

## Reproducible checks

Run `python -m unittest -v` after installing `requirements.txt`. The initial release includes 30 synthetic regression cases, covering both V0.1 and V0.2. Local Windows Python 3.14 tests passed; the initial GitHub Actions run also completed successfully.

Generate a non-proprietary example with `python make_demo.py`, then run `python preflight_v02.py demo.dxf --width 100 --height 100 --gap 1 --web 1`. Expect DIGITAL_PASS and no issues. No real customer files are needed.

## Known limits

- Curved geometry always requires REVIEW; exact clearance is not certified.
- Blocks, splines, ellipses, and unsupported entities are rejected.
- The validator cannot establish material properties, laser kerf, controller compatibility, assembly fit, or machine safety. Never treat DIGITAL_PASS as permission to cut.
- The project is newly public; external adoption has not been established.

## Feedback

Please report real false positives or missed issues using a synthetic minimal DXF and expected/actual JSON, without sharing client artwork or sensitive data.
