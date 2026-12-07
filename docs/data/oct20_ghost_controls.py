"""Structured-grouping controls for the per-shot phase explanation of high-b ghosting (2026-10-20 FSE).

For every complete b >= 4000 volume and every slice, oct20_ghost.pocs_phase is run with three groupings of the
centric k-space rows, each fitting a constant + readout-linear phase per group:
  shot  (8 groups)  - the acquisition structure (ETL16, 128 PE lines)
  echo  (16 groups) - twice the free parameters, but the echo-train structure (deterministic per-echo phase)
  half  (2 groups)  - ky < 0 versus ky >= 0 (shots 0-3 versus 4-7)
If the ghosts come from shot-to-shot phase, only the shot grouping should remove them.
Writes docs/data/oct20_ghost_controls.csv. Run from the repository root.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402


def main():
    rows = []
    for tag in c.TAGS:
        p = c.protocol(tag)
        if p["pe_order"] != 1 or p["etl"] != 16:
            continue
        im = c.images_complex(tag)
        for sl, z in enumerate(p["slice_offsets_mm"]):
            sup = g.support_mask(np.abs(im[0, sl]))
            for v in np.flatnonzero(c.acquired_volumes(tag)):
                if p["b_per_volume"][v] < 4000:
                    continue
                k, echo, shot = c.kspace(tag, v, sl)
                half = (np.arange(k.shape[0]) >= k.shape[0] // 2).astype(int)
                r = {name: g.pocs_phase(k, sup, group=grp) for name, grp in
                     (("shot", shot), ("echo", echo), ("half", half))}
                rows.append(dict(tag=tag, volume=int(v), slice=sl, z_mm=round(z, 2), b=p["b_per_volume"][v],
                                 gef_before=r["shot"]["before"]["gef"], gef_shot=r["shot"]["after"]["gef"],
                                 gef_echo=r["echo"]["after"]["gef"], gef_half=r["half"]["after"]["gef"]))
                print(rows[-1], flush=True)
    with (HERE / "oct20_ghost_controls.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    a = np.array([[r["gef_before"], r["gef_shot"], r["gef_echo"], r["gef_half"]] for r in rows])
    m = a[:, 0] > 0.2
    print("all: median before/shot/echo/half", np.round(np.median(a, 0), 3))
    print(f"GEF>0.2 (n={m.sum()}): median", np.round(np.median(a[m], 0), 3),
          f"shot<echo in {np.sum(a[m, 1] < a[m, 2])}/{m.sum()}")


if __name__ == "__main__":
    main()
