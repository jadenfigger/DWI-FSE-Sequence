"""Source-model regression gates for v1.84.

The checks interpret the actual v1.83/v1.84 PPL and PPR files. They verify the
new console controls, row timing fallback, int16 Delta decoding, scan rejection,
and navigator line counts. They do not certify the physical scanner model.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr"
BASELINE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
OUT = ROOT / "docs/v184/validation/v184_events.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> dict:
    missing = [str(p.relative_to(ROOT)) for p in (PPL, PPR, BASELINE) if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing v1.84 validation input(s): " + ", ".join(missing))

    from examples.v181_v1911_static_audit import audit

    test_stream = io.StringIO()
    test_result = unittest.TextTestRunner(stream=test_stream, verbosity=2).run(
        unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_v184.py")
    )
    static = audit(PPL, baseline_source=BASELINE)
    failures = [str(x) for x in test_result.failures]
    failures.extend(str(x) for x in test_result.errors)
    if not static["pass"]:
        failures.append("static image/jump audit failed")

    result = {
        "scope": "event-model and static-source checks; not vendor compilation or scanner qualification",
        "inputs": {"ppl_sha256": sha(PPL), "ppr_sha256": sha(PPR),
                   "baseline_ppl_sha256": sha(BASELINE)},
        "tests": {"run": test_result.testsRun, "failures": len(failures),
                  "output": test_stream.getvalue()},
        "static": {k: static[k] for k in
                   ("pass", "checks", "estimated_image_bytes", "relative_image_limit_bytes", "code_nodes")},
        "failures": failures,
        "pass": not failures,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", action="store_true", help="print only the pass/fail summary")
    args = parser.parse_args()
    result = run()
    if args.quiet:
        print(f"v1.84 validation: {'PASS' if result['pass'] else 'FAIL'} "
              f"({result['tests']['run']} tests, {result['static']['estimated_image_bytes']} modeled bytes)")
    else:
        print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
