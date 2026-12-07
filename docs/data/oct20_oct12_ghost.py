"""Today's (2026-10-20) ghost metric and per-shot phase autofocus applied to the 2026-10-12 in-vivo rat-brain FSE scans.

Scans: oct12_load keys iA, iD, iE, iF (v1.83 conventional FSE-DWI) and iB, iC (v1.912 ss-MGOT). For every acquired volume
and slice: GEF before, after true per-shot constant+readout-linear phase correction (shot = acquisition index // ETL),
and after the same correction with a random grouping of the k-space rows into the same number of equal-size groups
(control: same number of free parameters, no acquisition structure). Metric and autofocus are oct20_ghost unchanged;
columns mirror oct20_ghost_batch.py (tag -> key, plus version, n_shots).

Support = oct20_ghost.support_mask of the volume-0 (b10) magnitude image of the same slice. Complex images are the plain
centric-reordered 2D FFT of s["kspace"] (identical to the loader's magnitude images; no navigator correction).
Volume v belongs to diffusion row v % n (n = no_diff_acq = len(s["b"]); E == n for all six scans).
The fake-grouping permutations are drawn sequentially (scan -> slice -> volume) from default_rng(20261012) in the main
process before the work is farmed out, so the CSV does not depend on the number of worker processes.

Writes docs/data/oct20_oct12_ghost.csv (rewritten in full after each scan).
Run from the repository root: python docs/data/oct20_oct12_ghost.py [--workers N]
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                      # many small FFT/Powell jobs: one thread per process

import argparse  # noqa: E402
import csv  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from multiprocessing import Pool  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oct20_ghost as g  # noqa: E402
from oct12_load import load  # noqa: E402

OUT = Path(__file__).resolve().parent / "oct20_oct12_ghost.csv"
KEYS = ["iA", "iB", "iC", "iD", "iE", "iF"]
SEED = 20261012


def ft2(k):
    """Same conversion as the oct12_load magnitude images (complex)."""
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k)))


def _work(task):
    """Autofocus with the true shots and with the random-grouping control. Runs in a worker process."""
    k, sup, shot, fake = task
    af = g.autofocus(k, shot, sup)
    ff = g.autofocus(k, fake, sup, n_starts=3)
    a = np.angle(np.exp(1j * (af["a"] - np.angle(np.mean(np.exp(1j * af["a"]))))))
    b = af["b"] - af["b"].mean()
    return dict(
        sigma=af["before"]["sigma"],
        snr_support_before=af["before"]["snr_support_rms"], snr_support_after=af["after"]["snr_support_rms"],
        gef_before=af["before"]["gef"], gef_after_shot=af["after"]["gef"], gef_after_fake=ff["after"]["gef"],
        shot_phase_sd_deg=float(np.degrees(np.sqrt(np.mean(a ** 2)))),
        shot_linear_sd_rad=float(np.sqrt(np.mean(b ** 2))),
        shot_a_deg=" ".join(f"{x:.0f}" for x in np.degrees(af["a"])),
        shot_b_rad=" ".join(f"{x:.2f}" for x in af["b"]))


def write_csv(rows):
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def shot_labels(s):
    """Shot label of every k-space row (row = image row of s['kspace']); every shot must own exactly L rows."""
    N, L = s["N"], s["L"]
    shot_of_row = np.empty(N, int)
    shot_of_row[s["rows"]] = np.arange(N) // L
    counts = np.bincount(shot_of_row)
    if len(counts) != N // L or not np.all(counts == L):
        raise ValueError(f"{s['key']}: shots do not own exactly L={L} rows each: {counts.tolist()}")
    return shot_of_row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, min(14, (os.cpu_count() or 2) - 2)))
    args = ap.parse_args()
    rng = np.random.default_rng(SEED)
    rows = []
    t0 = time.time()
    with Pool(args.workers) as pool:
        for key in KEYS:
            s = load(key)
            kall = s["kspace"]
            E, S, N, L = s["E"], s["S"], s["N"], s["L"]
            n = len(s["b"])
            n_shots = N // L
            shot = shot_labels(s)
            ok = np.array([[bool(np.any(np.abs(kall[v, sl]) > 0)) for sl in range(S)] for v in range(E)])
            meta, tasks = [], []
            for sl in range(S):
                if not ok[0, sl]:
                    print(f"{key} slice {sl}: volume 0 not acquired, slice skipped", flush=True)
                    continue
                sup = g.support_mask(np.abs(ft2(kall[0, sl])))
                for v in range(E):
                    if not ok[v, sl]:
                        print(f"{key} v{v} slice {sl}: not acquired, skipped", flush=True)
                        continue
                    fake = rng.permutation(np.repeat(np.arange(n_shots), L))
                    meta.append((v, sl))
                    tasks.append((kall[v, sl], sup, shot, fake))
            print(f"== {key} {s['version']} E={E} S={S} N={N} ETL={L} shots={n_shots} nav={s['nav']}: "
                  f"{len(tasks)} autofocus pairs", flush=True)
            for i, ((v, sl), res) in enumerate(zip(meta, pool.imap(_work, tasks))):
                r = v % n
                z = s["offsets_mm"][sl]
                rows.append(dict(
                    key=key, version=s["version"], volume=v, slice=sl, z_mm=round(z, 3), b=float(s["b"][r]),
                    gx=float(s["vec"][r, 0]), gy=float(s["vec"][r, 1]), gz=float(s["vec"][r, 2]),
                    Delta_ms=s["big_delta_ms"], delta_ms=s["small_delta_ms"], te_ms=s["te"], tr_ms=s["tr"],
                    thk_mm=s["thickness_mm"], etl=L, n_shots=n_shots, rx_gain=s["gains"]["rx"], **res))
                print(f"{key} v{v} z{z:+.1f} b{s['b'][r]:.0f}: GEF {res['gef_before']:.3f} -> "
                      f"{res['gef_after_shot']:.3f} (fake {res['gef_after_fake']:.3f})  "
                      f"[{i + 1}/{len(tasks)}, {time.time() - t0:.0f}s]", flush=True)
            write_csv(rows)
            print(f"-- {key} done, wrote {OUT.name} ({len(rows)} rows, {time.time() - t0:.0f}s)", flush=True)
    print(f"wrote {OUT} ({len(rows)} rows) in {time.time() - t0:.0f}s")

    ref = [r for r in rows if r["key"] == "iA" and r["volume"] == 0 and r["z_mm"] == 0.0]
    if ref:
        r = ref[0]
        print(f"validation iA v0 (b{r['b']:.0f}) z=0: GEF {r['gef_before']:.4f} -> {r['gef_after_shot']:.4f} "
              f"(fake {r['gef_after_fake']:.4f}); phase sd {r['shot_phase_sd_deg']:.1f} deg, "
              f"linear sd {r['shot_linear_sd_rad']:.2f} rad\n  a (deg): {r['shot_a_deg']}\n  b (rad): {r['shot_b_rad']}")


if __name__ == "__main__":
    main()
