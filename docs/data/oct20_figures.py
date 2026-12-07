"""Publication figures for the 2026-10-20 in-vivo rat-brain diffusion report (v1.83/v1.84 FSE-DWI and lab EPI).

Writes PNGs (dpi 150, white background) into docs/figures/physical_scanner_2026-10-20/:
  overview_centre.png        centre-slice baseline / high-b / high-b after per-shot phase correction, every scan
  ghost_mechanism.png        ghost energy fraction before / after true per-shot correction / after control groupings
  adjacent_phase.png         adjacent-line phase-step circular SD, baseline vs high-b, per sequence group
  direction_dependence.png   12 Oct b/axis dependence (FSE iA, EPI) and today's GEF vs |gy|
  fat_streak.png             off-centre lateral streak: images and navigator signal retention
  motion_sensitivity_grid.png  first-moment velocity sensitivity (m1) over the planned Delta x b grid

Only the files named above are written; other agents' files in that folder are never touched.
Colours follow the dataviz skill: categorical slots blue #2a78d6, orange #eb6834, aqua #1baf7a (light mode),
text in ink colours, hairline recessive grid, one y-axis per panel, legend whenever >= 2 series.

Inputs (all under docs/data): oct20_common / oct20_ghost (k-space access and the per-shot POCS phase estimate),
oct20_ghost_fse.csv, oct20_ghost_epi.csv, oct20_adjacent_phase.csv, oct20_oct12_ghost.csv, oct20_fat_streak.csv.
Run from the repository root:  python docs/data/oct20_figures.py [overview mechanism adjacent direction streak motion]
(no arguments = all six; figures that need oct20_ghost_fse.csv wait up to 40 min for the batch to write it).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402

OUT = c.FIG
DPI = 150

# ------------------------------------------------------------------------------------------- style
INK1, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"          # categorical slots 1-3, fixed order
# sequential single-hue blue ramp (palette steps 100 ... 700), light -> dark
BLUE_RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
             "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "text.color": INK1, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.titlesize": 9.5, "axes.titlecolor": INK1,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.major.width": 0.8, "ytick.major.width": 0.8, "xtick.color": INK2,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.grid": False,
    "legend.frameon": False, "legend.fontsize": 8.5, "legend.labelcolor": INK2,
    "mathtext.default": "regular", "axes.unicode_minus": True,
})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    print("wrote", path, flush=True)
    return path


def style_axes(ax, grid="y"):
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(length=3, color=AXIS, labelsize=8.5)
    if grid:
        ax.grid(True, axis=grid, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)


def centre_slice(tag):
    return int(np.argmin(np.abs(np.array(c.protocol(tag)["slice_offsets_mm"]))))


def wait_for(path, minutes=40, every=30):
    t0 = time.time()
    while not Path(path).exists():
        if time.time() - t0 > minutes * 60:
            raise FileNotFoundError(f"{path} was not written within {minutes} min")
        print(f"waiting for {Path(path).name} ...", flush=True)
        time.sleep(every)
    time.sleep(2)                                  # let the writer finish flushing
    return pd.read_csv(path)


def fmt_dir(x, y, z):
    return f"({x:.2f}, {y:.2f}, {z:.2f})".replace("-", "−")


def get_epi_k():
    from get_mrd_3d4 import get_mrd_3d4
    k, _, _ = get_mrd_3d4(c.EPI_DIR / "EPI-DWI_10-20-2026_test0_o.MRD")
    return k[:, 0, :, 0]                                 # (2 vol, 3 slices, 128 PE, 168 read)


def ft2(k):
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k)))


# ============================================================================================ figure 1
# (label, FSE tag, baseline tag, baseline volume, high-b volume, version/sequence note)
OVERVIEW_COLS = [
    ("test0b", "test0b", "test0b", 0, 1, "v1.83"),
    ("test0", "test0", "test0", 0, 1, "v1.84"),
    ("test0c", "test0c", "test0c", 0, 1, "v1.84"),
    ("test0d", "test0d", "test0d", 0, 1, "v1.84"),
    ("test0e", "test0e", "test0e", 0, 1, "v1.84"),
    ("test0f", "test0f", "test0f", 0, 1, "v1.84"),
    ("test1 v1", "test1", "test1", 0, 1, "v1.84"),
    ("test1 v2", "test1", "test1", 0, 2, "v1.84"),
    ("test0g", "test0g", "test0g", 0, 1, "v1.84"),
    ("test0h", "test0h", "test0h", 0, 1, "v1.84"),
    ("test0i", "test0i", "test0i", 0, 1, "v1.84"),
    ("test2", "test2", "test0i", 0, 0, "v1.84, 1 line/shot"),
    ("EPI", None, None, 0, 1, "lab EPI"),
]
BLOCKS = [[0, 1, 2, 3, 4, 5], [6, 7, 8, 9, 10, 11, 12]]        # figure is wrapped into two blocks of columns
GROUP_START = {1, 8, 11, 12}          # a larger gap before these columns (scan groups)


def overview_data():
    """Per column: dict(header lines, base image, hi image (before), hi image (after), gef_b, gef_a, vmax, pixel aspect)."""
    cols = []
    ek = None
    for label, tag, btag, bvol, hvol, note in OVERVIEW_COLS:
        t0 = time.time()
        if tag is None:                                               # ---- EPI, centre slice (index 1)
            if ek is None:
                ek = get_epi_k()
            ep = c.epi_protocol()
            sl = 1
            sup = g.support_mask(np.abs(ft2(ek[0, sl])))
            grp = np.arange(ek.shape[2]) % 16
            res = g.pocs_phase(ek[1, sl], sup, group=grp)
            base = np.abs(ft2(ek[0, sl]))[:, ::-1]
            before = np.abs(res["img_before"])[:, ::-1]
            after = np.abs(res["img_after"])[:, ::-1]
            vec = ep["vec"][1]
            hdr = dict(b=ep["b"][1], d=vec, big=ep["big_delta_ms"], te=ep["te_ms"], fov=ep["fov_mm"],
                       bb=ep["b"][0], bbig=ep["big_delta_ms"])
            asp = (ep["fov_mm"] / 128) / (ep["fov_mm"] / 168)      # row height / column width -> square on screen
            cols.append(dict(label=label, note=note, hdr=hdr, base=base, before=before, after=after,
                             gef_b=res["before"]["gef"], gef_a=res["after"]["gef"], aspect=asp,
                             base_text="b 0", corr=True, scale_px=5.0 / ep["fov_mm"] * 168))
        else:
            p = c.protocol(tag)
            sl = centre_slice(tag)
            r = p["b_rows"][p["row_per_volume"][hvol]]
            pb = c.protocol(btag)
            rb = pb["b_rows"][pb["row_per_volume"][bvol]]
            base_img = np.abs(c.images_complex(btag)[bvol, centre_slice(btag)])
            hdr = dict(b=r["b"], d=(r["x"] / 1000, r["y"] / 1000, r["z"] / 1000), big=r["big_delta_us"] / 1000,
                       te=p["te_ms"], fov=p["fov_mm"], bb=rb["b"], bbig=rb["big_delta_us"] / 1000)
            if tag == "test2":                                         # single-echo, one PE line per excitation
                k, _, _ = c.kspace(tag, 0, sl)
                sup = g.support_mask(base_img)
                img = ft2(k)
                before = np.abs(img)
                gef_b = g.ghost_metrics(img, sup)["gef"]
                cols.append(dict(label=label, note=note, hdr=hdr, base=base_img, before=before, after=None,
                                 gef_b=gef_b, gef_a=None, aspect=1.0, base_text="b 0 (test0i)", corr=False,
                                 scale_px=5.0 / hdr["fov"] * 128))
            else:
                k, echo, shot = c.kspace(tag, hvol, sl)
                sup = g.support_mask(np.abs(c.images_complex(tag)[0, sl]))
                res = g.pocs_phase(k, sup, group=shot)
                cols.append(dict(label=label, note=note, hdr=hdr, base=base_img, before=np.abs(res["img_before"]),
                                 after=np.abs(res["img_after"]), gef_b=res["before"]["gef"], gef_a=res["after"]["gef"],
                                 aspect=1.0, base_text=f"b {rb['b']:.0f}", corr=True,
                                 scale_px=5.0 / hdr["fov"] * 128))
        cols[-1]["base_text"] = cols[-1]["base_text"] + f" · Δ {cols[-1]['hdr']['bbig']:.0f} ms"
        print(f"  overview {label}: GEF {cols[-1]['gef_b']:.3f} -> "
              f"{cols[-1]['gef_a'] if cols[-1]['gef_a'] is None else round(cols[-1]['gef_a'], 3)} "
              f"({time.time() - t0:.1f} s)", flush=True)
    return cols


def corner_label(ax, text, loc="tl", size=6.6):
    x, y, ha, va = {"tl": (0.03, 0.97, "left", "top"), "bl": (0.03, 0.03, "left", "bottom"),
                    "tr": (0.97, 0.97, "right", "top"), "br": (0.97, 0.03, "right", "bottom")}[loc]
    ax.text(x, y, text, transform=ax.transAxes, ha=ha, va=va, fontsize=size, color="white",
            bbox=dict(facecolor="black", alpha=0.62, edgecolor="none", pad=1.6, boxstyle="square,pad=0.25"))


def fig_overview():
    cols = overview_data()
    pw, gap_s, gap_b, left, right = 1.50, 0.07, 0.22, 0.78, 0.15      # inches
    row_h, row_gap, top_h, block_gap, bottom_h = 1.50, 0.08, 1.02, 0.18, 0.62
    block_w = []
    for blk in BLOCKS:
        w = left + right + len(blk) * pw + sum(gap_b if i in GROUP_START else gap_s for i in blk[1:])
        block_w.append(w)
    W = max(block_w)
    block_h = top_h + 3 * row_h + 2 * row_gap
    H = len(BLOCKS) * block_h + (len(BLOCKS) - 1) * block_gap + bottom_h
    fig = plt.figure(figsize=(W, H))
    row_names = ["(a) baseline", "(b) high-b\nuncorrected", "(c) high-b, per-shot\nphase corrected"]
    for bi, blk in enumerate(BLOCKS):
        y_top = H - bi * (block_h + block_gap)
        x = left
        for j, i in enumerate(blk):
            if j:
                x += gap_b if i in GROUP_START else gap_s
            col, h = cols[i], cols[i]["hdr"]
            cx = (x + pw / 2) / W
            hy = y_top - 0.08
            fig.text(cx, hy / H, col["label"], ha="center", va="top", fontsize=9.5, color=INK1, fontweight="bold")
            fig.text(cx, (hy - 0.20) / H, f"b {h['b']:.0f} s/mm²  ·  {col['note']}", ha="center", va="top",
                     fontsize=7.0, color=INK2)
            fig.text(cx, (hy - 0.36) / H, fmt_dir(*h["d"]), ha="center", va="top", fontsize=7.2, color=INK2)
            fig.text(cx, (hy - 0.52) / H, f"Δ {h['big']:.0f} ms  ·  TE {h['te']:.0f} ms", ha="center",
                     va="top", fontsize=7.2, color=INK2)
            fig.text(cx, (hy - 0.68) / H, f"FOV {h['fov']:.0f} mm", ha="center", va="top", fontsize=6.8, color=MUTED)
            vmax_hi = np.percentile(col["after"] if col["after"] is not None else col["before"], 99.5)
            panels = [(0, col["base"], np.percentile(col["base"], 99.5)), (1, col["before"], vmax_hi),
                      (2, col["after"], vmax_hi)]
            for row, img, vmax in panels:
                y0 = y_top - top_h - (row + 1) * row_h - row * row_gap
                ax = fig.add_axes([x / W, y0 / H, pw / W, row_h / H])
                if img is None:
                    ax.set_xticks([]); ax.set_yticks([])
                    for s_ in ax.spines.values():
                        s_.set_visible(True); s_.set_color(AXIS); s_.set_linewidth(0.8)
                    ax.text(0.5, 0.5, "1 line per shot —\nnot correctable", ha="center", va="center",
                            transform=ax.transAxes, fontsize=8, color=INK2)
                    continue
                ax.imshow(img, cmap="gray", vmin=0, vmax=vmax, aspect=col["aspect"], interpolation="nearest")
                ax.axis("off")
                if row == 0:
                    corner_label(ax, col["base_text"], "tl", 7.0)
                    npx, nx, y_px = col["scale_px"], img.shape[1], img.shape[0] - 7
                    ax.plot([nx - 5 - npx, nx - 5], [y_px, y_px], color="white", lw=1.4, solid_capstyle="butt")
                    ax.text(nx - 5 - npx / 2, y_px - 3, "5 mm", color="white", fontsize=6.0, ha="center", va="bottom")
                else:
                    corner_label(ax, f"GEF {col['gef_b'] if row == 1 else col['gef_a']:.2f}", "tl", 7.8)
            x += pw
        for row, nm in enumerate(row_names):
            y_mid = y_top - top_h - row * (row_h + row_gap) - row_h / 2
            fig.text(0.30 / W, y_mid / H, nm, rotation=90, ha="center", va="center", fontsize=8.4, color=INK1,
                     linespacing=1.25)
    foot = ("Centre slice of each scan (EPI: middle of 3 slices). Row (a) is windowed to its own 99.5th percentile; rows (b) and (c) share one window per "
            "column (99.5th percentile of the corrected image), so the correction is visually comparable.\n"
            "GEF = ghost energy fraction: share of the object's signal energy displaced outside the head support (support from that scan's baseline). "
            "Correction = per-shot constant + readout-linear phase fitted by support-constrained POCS\n"
            "(shot = k-space acquisition shot; EPI shot = row mod 16). Phase encode runs top-bottom (dorsal at top as stored), readout left-right. "
            "The test2 baseline is the test0i b0 image (same geometry, TE 34 ms). Scale bars 5 mm.")
    fig.text(left / W, 0.08 / H, foot, ha="left", va="bottom", fontsize=7.2, color=INK2, linespacing=1.4)
    save(fig, "overview_centre.png")
    return cols


# ============================================================================================ figure 2
def _jitter(vals, step):
    """Deterministic zig-zag horizontal offsets for points sharing (almost) the same x."""
    vals = np.asarray(vals, float)
    rank = np.argsort(np.argsort(vals))                      # 0 = smallest value
    zig = np.array([0, 1, -1, 2, -2, 3, -3, 4, -4])[rank]      # alternate sides so spread does not imitate a trend
    return zig * step


def fig_mechanism():
    f = wait_for(HERE / "oct20_ghost_fse.csv")
    ctl = pd.read_csv(HERE / "oct20_ghost_controls.csv")
    e = pd.read_csv(HERE / "oct20_ghost_epi.csv")
    e = e[e.scan == "EPI-1020"]
    cen = f[np.abs(f.z_mm) < 0.01]
    hi = cen[cen.b >= 4000].merge(ctl[["tag", "volume", "slice", "gef_echo"]], on=["tag", "volume", "slice"], how="left")
    rows = []
    for _, r in hi.iterrows():
        lab = f"FSE  {r.tag}" + (f" v{int(r.volume)}" if r.tag == "test1" else "")
        rows.append(dict(label=lab, mod="FSE", detail=f"Δ {r.Delta_ms:.0f} ms  {fmt_dir(r.gx, r.gy, r.gz)}", before=r.gef_before,
                         shot=r.gef_after_shot, control=r.gef_echo, rand=r.gef_after_fake))
    for _, r in e[e.b >= 4000].iterrows():
        rows.append(dict(label=("EPI  z " + (f"{r.z_mm:+.1f}".replace("-", "−") if abs(r.z_mm) > 0.01 else "0.0") + " mm"), mod="EPI",
                         detail=f"Δ {r.Delta_ms:.0f} ms  {fmt_dir(r.gx, r.gy, r.gz)}", before=r.gef_before, shot=r.gef_after_shot,
                         control=r.gef_after_contiguous, rand=r.gef_after_fake))
    df = pd.DataFrame(rows).sort_values("before", ascending=True).reset_index(drop=True)      # worst ghosting at the top
    b0 = pd.concat([cen[cen.b <= 10].gef_before, e[(e.b == 0) & (np.abs(e.z_mm) < 0.01)].gef_before])
    lo, hi_b0 = float(b0.min()), float(b0.max())
    n = len(df)
    Hin = 0.40 * n + 2.15
    fig, ax = plt.subplots(figsize=(10.4, Hin))
    fig.subplots_adjust(left=0.27, right=0.85, top=1 - 0.95 / Hin, bottom=0.95 / Hin)
    ax.axvspan(lo, hi_b0, color="#d9d8d1", alpha=0.55, lw=0, zorder=0)
    y = np.arange(n)
    for yi, r in zip(y, df.itertuples()):
        vals = [v for v in (r.before, r.shot, r.control, r.rand) if np.isfinite(v)]
        ax.plot([min(vals), max(vals)], [yi, yi], color=AXIS, lw=1.0, zorder=1)
    ax.scatter(df.rand, y, s=22, facecolor="white", edgecolor=MUTED, linewidth=0.9, zorder=2.5)
    ax.scatter(df.control, y, s=52, marker="D", color=AQUA, edgecolor="white", linewidth=1.0, zorder=3)
    ax.scatter(df.shot, y, s=56, color=BLUE, edgecolor="white", linewidth=1.2, zorder=4)
    ax.scatter(df.before, y, s=56, color=ORANGE, edgecolor="white", linewidth=1.2, zorder=3.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r.label for r in df.itertuples()], fontsize=8.8, color=INK1)
    ax.set_ylim(-0.6, n + 0.45)
    ax.set_xlim(0, 0.9)
    ax.set_xlabel("ghost energy fraction (centre slice)", fontsize=9)
    ax.set_xticks(np.arange(0, 0.91, 0.1))
    style_axes(ax, "x")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    # detail line (duration, direction) in muted ink under the row label
    for yi, r in zip(y, df.itertuples()):
        ax.annotate(r.detail, xy=(0, yi), xycoords=ax.get_yaxis_transform(), xytext=(-8, -9.5), textcoords="offset points",
                    ha="right", va="center", fontsize=6.8, color=MUTED, annotation_clip=False)
    # right-hand column: before -> after per shot
    ax.text(1.015, n - 0.55, "before → after\nper-shot", transform=ax.get_yaxis_transform(), ha="left", va="bottom",
            fontsize=7.8, color=INK2, linespacing=1.25)
    for yi, r in zip(y, df.itertuples()):
        ax.text(1.015, yi, f"{r.before:.2f} → {r.shot:.2f}", transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=8, color=INK2)
    ax.text((lo + hi_b0) / 2, n - 0.45, f"b0 range\n{lo:.2f}–{hi_b0:.2f}", ha="center", va="bottom", fontsize=7.2, color=INK2, linespacing=1.15)
    handles = [Line2D([], [], marker="o", ls="", color=ORANGE, mec="white", ms=7.5, label="before correction"),
               Line2D([], [], marker="o", ls="", color=BLUE, mec="white", ms=7.5, label="after per-shot correction"),
               Line2D([], [], marker="D", ls="", color=AQUA, mec="white", ms=6.5,
                      label="control: per-echo grouping (FSE) / contiguous 8-row grouping (EPI)"),
               Line2D([], [], marker="o", ls="", mfc="white", mec=MUTED, ms=5, label="control: random grouping (same group count)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.02, 0.995), ncol=2, fontsize=8.4, columnspacing=1.6,
               handletextpad=0.4, labelspacing=0.5)
    fig.text(0.02, 0.012, "Each row is one b ≥ 4000 volume: FSE centre slice (z = 0; test1 v3 excluded as partial) and the three EPI slices. Grey band: range of the\n"
             "uncorrected ghost energy fraction over all b0 volumes at the centre slice (FSE + EPI). test0b has no per-echo control (ETL 8).",
             fontsize=7.4, color=INK2, ha="left", va="bottom", linespacing=1.35)
    save(fig, "ghost_mechanism.png")
    return df, (lo, hi_b0)


# ============================================================================================ figure 3
def fig_adjacent():
    a = pd.read_csv(HERE / "oct20_adjacent_phase.csv")
    groups = [("FSE today", a[a.scan.str.startswith("test") & (a.scan != "test2")]),
              ("EPI today", a[a.scan == "EPI-1020"]),
              ("EPI 12 Oct", a[a.scan == "EPI-1012-invivoA"]),
              ("single-echo test2", a[a.scan == "test2"])]
    rng = np.random.default_rng(20261020)
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    fig.subplots_adjust(left=0.10, right=0.97, top=0.80, bottom=0.18)
    ax.set_xlim(-0.6, 3.6)
    ax.set_ylim(0, 125)
    lab_ticks = []
    summary = {}
    for gi, (name, d) in enumerate(groups):
        base = d[d.b <= 10]
        high = d[d.b >= 3000]
        lab_ticks.append(f"{name}\n(n = {len(base)} | {len(high)})" if len(base) else f"{name}\n(n = {len(high)}, high-b only)")
        summary[name] = (base.adj_phase_circsd_deg.median() if len(base) else np.nan, high.adj_phase_circsd_deg.median())
        for off, sub, colr in ((-0.17, base, BLUE), (0.17, high, ORANGE)):
            if not len(sub):
                continue
            v = sub.adj_phase_circsd_deg.values
            xj = gi + off + rng.uniform(-0.07, 0.07, len(v))
            ring = np.zeros(len(v), bool)
            if name == "EPI 12 Oct" and colr == ORANGE:
                ring = (sub.b.values == 6000) & (sub.slice.values == 1)
                xj[ring] = gi + off
            ax.scatter(xj[~ring], v[~ring], s=50, color=colr, edgecolor="white", linewidth=1.0, zorder=3)
            if ring.any():
                ax.scatter(xj[ring], v[ring], s=64, color=colr, edgecolor=INK1, linewidth=1.2, zorder=4)
                for xx, vv, rr in zip(xj[ring], v[ring], sub[ring].itertuples()):
                    letter = "x" if rr.gx == 1 else "y" if rr.gy == 1 else "z"
                    ax.text(xx + 0.075, vv, letter, fontsize=9.5, color=INK1, ha="left", va="center", fontweight="bold")
            ax.plot([gi + off - 0.09, gi + off + 0.09], [np.median(v)] * 2, color=INK2, lw=1.3, zorder=5, solid_capstyle="butt")
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(lab_ticks, fontsize=8.6)
    ax.set_ylabel("adjacent-line phase step, circular SD (°)", fontsize=9)
    style_axes(ax, "y")
    ax.tick_params(axis="x", length=0)
    for xv in (0.5, 1.5, 2.5):
        ax.axvline(xv, color=GRID, lw=0.8, zorder=0)
    handles = [Line2D([], [], marker="o", ls="", color=BLUE, mec="white", ms=8, label="baseline (b0; b10 for test0b)"),
               Line2D([], [], marker="o", ls="", color=ORANGE, mec="white", ms=8, label="high-b (b ≥ 3000)"),
               Line2D([], [], color=INK2, lw=1.3, label="median"),
               Line2D([], [], marker="o", ls="", color=ORANGE, mec=INK1, mew=1.2, ms=8, label="12 Oct EPI, b 6000, centre slice, by axis")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.09, 0.915), ncol=2, fontsize=8.4, columnspacing=1.6, handletextpad=0.4)
    fig.text(0.02, 0.975, "Adjacent-line phase step: baseline versus high-b volumes", fontsize=10.5, fontweight="bold",
             ha="left", va="top")
    fig.text(0.02, 0.012, "Step = angle(Σx k[r+1]·conj(k[r])) over central k-space rows (FSE 52–76, EPI 18–39), circular SD per volume and slice. FSE: "
             "centre slice;\nEPI: all three slices; 12 Oct EPI b 1000 volumes not shown. test2 has no baseline volume.", fontsize=7.6, color=INK2,
             ha="left", va="bottom", linespacing=1.35)
    save(fig, "adjacent_phase.png")
    return summary


# ============================================================================================ figure 4
AXIS_COL = {"x": BLUE, "y": ORANGE, "z": AQUA}
AXIS_NAME = {"x": "x (read)", "y": "y (phase encode)", "z": "z (slice)"}


def _axis_of(r):
    return "x" if abs(r.gx) > 0.5 else "y" if abs(r.gy) > 0.5 else "z"


def _spread_labels(ys, min_gap):
    """Label y positions (same order as ys) at least min_gap apart, kept as close to ys as possible."""
    order = np.argsort(ys)
    pos = np.array(ys, float)[order]
    for _ in range(50):
        moved = False
        for i in range(1, len(pos)):
            if pos[i] - pos[i - 1] < min_gap - 1e-9:
                mid = (pos[i] + pos[i - 1]) / 2
                pos[i - 1], pos[i] = mid - min_gap / 2, mid + min_gap / 2
                moved = True
        if not moved:
            break
    out = np.empty_like(pos)
    out[order] = pos
    return out


def fig_direction():
    o = pd.read_csv(HERE / "oct20_oct12_ghost.csv")
    ia = o[(o.key == "iA") & (np.abs(o.z_mm) < 0.01)]
    e12 = pd.read_csv(HERE / "oct20_ghost_epi.csv")
    e20 = e12[e12.scan == "EPI-1020"]
    e12 = e12[e12.scan == "EPI-1012-invivoA"]
    f = wait_for(HERE / "oct20_ghost_fse.csv")
    fig = plt.figure(figsize=(14.4, 5.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.25], left=0.055, right=0.985, top=0.84, bottom=0.15, wspace=0.16)
    axa = fig.add_subplot(gs[0])
    axb = fig.add_subplot(gs[1], sharey=axa)
    axc = fig.add_subplot(gs[2], sharey=axa)
    bs = [1000, 3000, 6000]
    ends_store = {}

    def series_panel(ax, df, title, sub, per_slice):
        ends = {}
        for k in "xyz":
            col = AXIS_COL[k]
            m = []
            for xi, b in enumerate(bs):
                s_ = df[(df.b == b) & (df.apply(_axis_of, axis=1) == k)]
                m.append(s_.gef_before.mean())
                if per_slice:
                    ax.scatter([xi] * len(s_), s_.gef_before, s=16, color=col, alpha=0.5, linewidth=0, zorder=2)
            ax.plot(range(3), m, color=col, lw=1.8, zorder=3)
            ax.scatter(range(3), m, s=52, color=col, edgecolor="white", linewidth=1.2, zorder=4)
            ends[k] = m[-1]
        ys = [ends[k] for k in "xyz"]
        lab_y = _spread_labels(ys, 0.05)
        for k, ye, yl in zip("xyz", ys, lab_y):
            ax.plot([2.08, 2.17], [ye, yl], color=AXIS, lw=0.8, clip_on=False)
            ax.text(2.2, yl, k, fontsize=9.5, color=INK1, ha="left", va="center", clip_on=False, fontweight="bold")
        ax.set_xticks(range(3))
        ax.set_xticklabels([str(b) for b in bs])
        ax.set_xlim(-0.35, 2.55)
        ax.set_xlabel("b-value (s/mm²)", fontsize=9)
        ax.set_title(title, loc="left", fontsize=9.6, fontweight="bold", pad=22)
        ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=8.2, color=INK2, va="bottom")
        style_axes(ax, "y")
        handles = [Line2D([0], [0], color=AXIS_COL[k], lw=1.8, marker="o", ms=6.5, mec="white", label=AXIS_NAME[k]) for k in "xyz"]
        ax.legend(handles=handles, loc="upper left", fontsize=8.2, handlelength=1.8, handletextpad=0.5, labelspacing=0.35)
        return ends

    ends_a = series_panel(axa, ia, "12 Oct, FSE iA (v1.83)", "centre slice z = 0, uncorrected", per_slice=False)
    ends_b = series_panel(axb, e12, "12 Oct, EPI in vivo", "mean of 3 slices (faint dots: each slice), uncorrected", per_slice=True)
    axa.set_ylim(0, 1.0)
    axa.set_ylabel("ghost energy fraction (centre slice)", fontsize=9)
    axb.tick_params(labelleft=True)
    axc.tick_params(labelleft=True)
    # ---- panel c: today's high-b vs |gy|
    cen = f[(np.abs(f.z_mm) < 0.01) & (f.b >= 4000)].copy()
    cen["agy"] = cen.gy.abs()
    ep = e20[e20.b >= 4000].copy()
    ep["agy"] = ep.gy.abs()
    repeats = ["test0", "test0c", "test0d", "test0e", "test0f"]
    cen["x"] = cen.agy
    for _, grp in cen.groupby(cen.agy.round(2)):
        cen.loc[grp.index, "x"] = grp.agy + _jitter(grp.gef_before, 0.022)
    ep["x"] = ep.agy + _jitter(ep.gef_before, 0.022)
    rep = cen[cen.tag.isin(repeats)]
    oth = cen[~cen.tag.isin(repeats)]
    axc.scatter(oth.x, oth.gef_before, s=56, color=BLUE, edgecolor="white", linewidth=1.2, zorder=3)
    axc.scatter(rep.x, rep.gef_before, s=56, color=BLUE, edgecolor=INK1, linewidth=1.3, zorder=4)
    axc.scatter(ep.x, ep.gef_before, s=56, marker="D", color=ORANGE, edgecolor="white", linewidth=1.2, zorder=3)
    xr = rep.x.max() + 0.045
    lo_r, hi_r = rep.gef_before.min(), rep.gef_before.max()
    axc.plot([xr, xr + 0.02, xr + 0.02, xr], [lo_r, lo_r, hi_r, hi_r], color=INK2, lw=1.0, clip_on=False)
    axc.text(xr + 0.045, (lo_r + hi_r) / 2, f"same protocol ×5\n(test0, c, d, e, f)\nGEF {lo_r:.2f}–{hi_r:.2f}", fontsize=8.2,
             color=INK2, ha="left", va="center", linespacing=1.3)
    axc.set_xlim(-0.08, 1.05)
    axc.set_xlabel("|g$_y$|: absolute phase-encode component of the diffusion direction", fontsize=9)
    axc.set_title("20 Oct, all high-b volumes (b ≥ 4000)", loc="left", fontsize=9.6, fontweight="bold", pad=22)
    axc.text(0, 1.015, "FSE centre slice, EPI three slices, uncorrected", transform=axc.transAxes, fontsize=8.2, color=INK2, va="bottom")
    style_axes(axc, "y")
    handles = [Line2D([], [], marker="o", ls="", color=BLUE, mec="white", ms=7.5, label="FSE (ringed: the five identical-protocol repeats)"),
               Line2D([], [], marker="D", ls="", color=ORANGE, mec="white", ms=6.5, label="EPI (b 6000)")]
    axc.legend(handles=handles, loc="upper right", fontsize=8.2, handletextpad=0.4, labelspacing=0.4)
    fig.text(0.055, 0.025, "Panels share the y-axis. Colours in panels 1–2 are the diffusion axis; in panel 3 they are the modality. 12 Oct b 1000/3000/6000 use "
             "Δ 30 ms; iA single-axis directions are x (1,0,0), y (0,1,0), z (0,0,1). Points at equal |g$_y$| are spread horizontally.",
             fontsize=7.6, color=INK2, ha="left", va="bottom")
    save(fig, "direction_dependence.png")
    return dict(ia=ia, ends_a=ends_a, ends_b=ends_b, rep=rep)


# ============================================================================================ figure 5
STREAK_TAGS = ["test0", "test0c", "test0d", "test0e", "test0f"]


def fig_streak():
    fs = pd.read_csv(HERE / "oct20_fat_streak.csv")
    top = fs[(fs.slice == 4)].set_index("tag").loc[STREAK_TAGS]
    tag, sl = "test0d", 4
    z = float(top.loc[tag, "z_mm"])
    col = int(top.loc[tag, "streak_col"])
    im = c.images(tag)
    p = c.protocol(tag)
    hi = p["b_rows"][p["row_per_volume"][1]]
    fig = plt.figure(figsize=(11.6, 5.2))
    pw, ph = 3.0 / 11.6, 3.0 / 5.2
    axb0 = fig.add_axes([0.035, 0.175, pw, ph])
    axb6 = fig.add_axes([0.035 + pw + 0.012, 0.175, pw, ph])
    for ax, v, ttl in ((axb0, 0, "b 0 (\u0394 15 ms)"),
                       (axb6, 1, f"b {hi['b']:.0f}  {fmt_dir(hi['x'] / 1000, hi['y'] / 1000, hi['z'] / 1000)}  (\u0394 {hi['big_delta_us'] / 1000:.0f} ms)")):
        img = im[v, sl]
        ax.imshow(img, cmap="gray", vmin=0, vmax=np.percentile(img, 99.5), aspect=1.0, interpolation="nearest")
        ax.axis("off")
        ax.set_title(ttl, fontsize=8.8, color=INK1, pad=15, loc="left")
        ax.plot([col], [-2.5], marker="v", ms=6.5, color=INK1, clip_on=False, mec="white", mew=0.8)
    axb6.text(col + 3, -3.0, f"streak, col {col}", fontsize=7.6, color=INK1, ha="left", va="bottom", clip_on=False)
    fig.text(0.035, 0.965, f"test0d, slice z = {z:+.0f} mm: baseline and b 6000 images (full FOV, each windowed to its 99.5th percentile)",
             fontsize=9.6, fontweight="bold", ha="left", va="top")
    fig.text(0.035, 0.115, "Phase encode top\u2013bottom, readout left\u2013right. The triangle marks the readout column of the lateral streak\n"
             "(outside the brain), which is bright on the b 6000 image.", fontsize=7.8, color=INK2, ha="left", va="top", linespacing=1.35)
    # ---- retention panel
    ax = fig.add_axes([0.665, 0.285, 0.31, 0.55])
    x = np.arange(len(STREAK_TAGS))
    ys, yb = top.streak_retention.values, top.brain_retention.values
    for xi, a, b in zip(x, ys, yb):
        ax.plot([xi, xi], [b, a], color=AXIS, lw=1.0, zorder=1)
    ax.scatter(x, yb, s=64, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3, label="Brain (columns 50\u201389)")
    ax.scatter(x, ys, s=64, color=ORANGE, edgecolor="white", linewidth=1.5, zorder=3, label="Streak column (\u00b12 columns)")
    for xi, a, b, adc_s, adc_b in zip(x, ys, yb, top.streak_adc_e3.values, top.brain_adc_e3.values):
        ax.text(xi + 0.12, a, f"ADC {adc_s:.2f}", fontsize=7.8, color=INK2, ha="left", va="center")
        ax.text(xi + 0.12, b + 0.002, f"ADC {adc_b:.2f}", fontsize=7.8, color=INK2, ha="left", va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{t}\n{top.loc[t, 'z_mm']:+.0f} mm" for t in STREAK_TAGS], fontsize=8.2)
    ax.set_xlim(-0.45, len(x) - 0.2)
    ax.set_ylim(0, 0.5)
    ax.set_ylabel("navigator retention  (b 6000 / b 0)", fontsize=8.8)
    style_axes(ax, "y")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1, fontsize=8.4, handletextpad=0.4, borderaxespad=0.3)
    fig.text(0.665, 0.965, "Navigator signal retention at b 6000: streak vs brain", fontsize=9.6, fontweight="bold",
             ha="left", va="top")
    fig.text(0.665, 0.115, "Volume-navigator signal at b 6000 / b 0, background subtracted;" + chr(10) +
             "slice z = +5 mm (test0, test0c) and +6 mm (test0d" + chr(8211) + "f)." + chr(10) +
             "Text labels: apparent ADC = " + chr(8722) + "ln(retention)/6000, in 10" + chr(8315) + chr(179) + " mm" + chr(178) + "/s.",
             fontsize=7.8, color=INK2, ha="left", va="top", linespacing=1.35)
    save(fig, "fat_streak.png")
    return top


# ============================================================================================ figure 6
GAMMA = 2.675222e8            # rad/s/T


def m1_grid(b_s_mm2, big_ms, small_ms):
    """Rectangular Stejskal-Tanner lobes: G = sqrt(b / (gamma^2 delta^2 (Delta - delta/3))), m1 = gamma G delta Delta.
    b in s/mm^2 (converted to s/m^2); returns (G in mT/m, m1 in rad per mm/s)."""
    b = b_s_mm2 * 1e6
    d, D = small_ms * 1e-3, big_ms * 1e-3
    G = np.sqrt(b / (GAMMA ** 2 * d ** 2 * (D - d / 3)))
    m1 = GAMMA * G * d * D                           # rad per (m/s)
    return G * 1e3, m1 / 1e3


def lum(hexcol):
    rgb = np.array([int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    rgb = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(rgb @ [0.2126, 0.7152, 0.0722])


def text_on(hexcol):
    L = lum(hexcol)
    return "#ffffff" if (1.05 / (L + 0.05)) > ((L + 0.05) / (lum(INK1) + 0.05)) else INK1


def fig_motion():
    from matplotlib.colors import to_hex, Normalize
    from matplotlib.patches import Rectangle, Circle
    cmap = LinearSegmentedColormap.from_list("blue_seq", BLUE_RAMP)
    Ds, Bs, delta = [15, 25, 35, 45], [1000, 2500, 4000, 6000], 5.0
    M = np.array([[m1_grid(b, D, delta)[1] for b in Bs] for D in Ds])
    Gm = np.array([[m1_grid(b, D, delta)[0] for b in Bs] for D in Ds])
    norm = Normalize(vmin=M.min(), vmax=M.max())
    ref = [(1000, "clean on all axes", (0, 0, 0)), (3000, "y ghosted", (0, 1, 0)), (6000, "all axes ghosted", (1, 1, 1))]
    ref_vals = [m1_grid(b, 30, 4.0) for b, _, _ in ref]
    print("  motion grid m1:\n", np.round(M, 2), "\n  G mT/m:\n", np.round(Gm, 0))
    print("  reference strip (G mT/m, m1):", [(round(a, 0), round(b, 2)) for a, b in ref_vals])

    W, H = 7.6, 7.8
    fig = plt.figure(figsize=(W, H))
    fig.text(0.04, 0.972, "First-moment velocity sensitivity of the planned diffusion grid", fontsize=11.5, fontweight="bold",
             ha="left", va="top")
    fig.text(0.04, 0.938, "m1 in rad per mm/s, rectangular Stejskal\u2013Tanner lobes, \u03b4 = 5 ms. Small figure under each value: gradient "
             "amplitude G in mT/m.\nG = \u221a(b / (\u03b3\u00b2\u03b4\u00b2(\u0394 \u2212 \u03b4/3))),  m1 = \u03b3 G \u03b4 \u0394,  "
             "\u03b3 = 2.675 \u00d7 10\u2078 rad/s/T.", fontsize=8.4, color=INK2, ha="left", va="top", linespacing=1.4)
    ax = fig.add_axes([0.14, 0.345, 0.70, 0.455])
    ax.set_xlim(0, 4); ax.set_ylim(4, 0)
    for i in range(4):
        for j in range(4):
            col = to_hex(cmap(norm(M[i, j])))
            ax.add_patch(Rectangle((j + 0.015, i + 0.015), 0.97, 0.97, facecolor=col, edgecolor="none"))   # 2 px surface gap
            tc = text_on(col)
            ax.text(j + 0.5, i + 0.43, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=15, fontweight="bold", color=tc)
            ax.text(j + 0.5, i + 0.74, f"G {Gm[i, j]:.0f} mT/m", ha="center", va="center", fontsize=8, color=tc)
    ax.set_xticks(np.arange(4) + 0.5); ax.set_xticklabels([f"{b}" for b in Bs], fontsize=9.5)
    ax.set_yticks(np.arange(4) + 0.5); ax.set_yticklabels([f"{D}" for D in Ds], fontsize=9.5)
    ax.xaxis.tick_top(); ax.xaxis.set_label_position("top")
    ax.set_xlabel("b-value (s/mm\u00b2)", fontsize=9.5, labelpad=7)
    ax.set_ylabel("diffusion time \u0394 (ms)", fontsize=9.5, labelpad=7)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    # colour scale
    cax = fig.add_axes([0.875, 0.345, 0.022, 0.455])
    grad = np.linspace(1, 0, 256)[:, None]
    cax.imshow(grad, cmap=cmap, aspect="auto", extent=[0, 1, M.min(), M.max()])
    cax.set_xticks([]); cax.yaxis.tick_right(); cax.tick_params(length=2, labelsize=8, color=AXIS)
    for sp in cax.spines.values():
        sp.set_visible(False)
    cax.set_ylabel("m1 (rad per mm/s)", fontsize=8.5, rotation=270, labelpad=13)
    cax.yaxis.set_label_position("right")
    # reference strip
    fig.text(0.04, 0.285, "In vivo reference, not on the grid: 12 Oct iA (v1.83), \u0394 = 30 ms, \u03b4 = 4 ms (rectangular lobes, same formula)",
             fontsize=9, fontweight="bold", ha="left", va="top")
    sax = fig.add_axes([0.04, 0.035, 0.92, 0.205])
    sax.set_xlim(0, 3 * 1.0 + 0.9); sax.set_ylim(1.28, 0)
    sax.axis("off")
    for k, ((b, status, flags), (G, m1)) in enumerate(zip(ref, ref_vals)):
        x0 = k * 1.0 + 0.0
        col = to_hex(cmap(norm(m1)))
        sax.add_patch(Rectangle((x0 + 0.01, 0.0), 0.97, 0.80, facecolor=col, edgecolor="none"))
        tc = text_on(col)
        sax.text(x0 + 0.5, 0.17, f"b {b}", ha="center", va="center", fontsize=9, color=tc)
        sax.text(x0 + 0.5, 0.43, f"{m1:.1f}", ha="center", va="center", fontsize=15, fontweight="bold", color=tc)
        sax.text(x0 + 0.5, 0.68, f"G {G:.0f} mT/m", ha="center", va="center", fontsize=8, color=tc)
        sax.text(x0 + 0.5, 0.97, status, ha="center", va="center", fontsize=8.6, color=INK1)
        for q, (fl, nm) in enumerate(zip(flags, "xyz")):
            cx = x0 + 0.5 + (q - 1) * 0.24
            sax.scatter([cx], [1.15], s=46, facecolor=INK1 if fl else "white", edgecolor=INK1, linewidth=0.9, zorder=3)
            sax.text(cx + 0.06, 1.15, nm, fontsize=8, color=INK2, ha="left", va="center")
    sax.text(3.03, 0.40, "Filled circle: ghosted on that\ndiffusion axis (x read, y phase\nencode, z slice); open circle:\nclean. Colour uses the same\nscale as the grid.",
             fontsize=7.8, color=INK2, ha="left", va="center", linespacing=1.35)
    save(fig, "motion_sensitivity_grid.png")
    return dict(M=M, G=Gm, ref=ref_vals)


# ============================================================================================ main
FIGS = {"overview": fig_overview, "motion": fig_motion, "streak": fig_streak, "mechanism": fig_mechanism, "adjacent": fig_adjacent, "direction": fig_direction}


def main(argv):
    names = argv or list(FIGS)
    for nm in names:
        print(f"== {nm}", flush=True)
        FIGS[nm]()


if __name__ == "__main__":
    main(sys.argv[1:])
