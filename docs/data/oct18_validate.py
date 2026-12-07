"""Read-only raw-data audit of oct18_common; writes auditable results under runs/."""
from __future__ import annotations
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import oct18_common as c
from get_mrd_3d4 import get_mrd_3d4
from shot_navigator import split_mode2
from bare_bones_recon_fse import read_diffusion


def run():
    report = {"scans": [], "contracts": [], "aborted": {}, "synthetic_phase": []}
    for pe, etl, nav, count in [(128,8,1,136),(128,16,1,144),(128,32,1,160),(64,16,1,80),(128,16,0,128),(128,16,2,153)]:
        assert c.raw_view_contract(pe,etl,nav) == count
        k = np.repeat(np.arange(count)[:,None], 4, axis=1).astype(np.complex64)
        parts = c.split_views(k,nav,etl,pe)
        assert len(np.unique(parts["pe_row"])) == pe
        assert parts["img_lines"].shape == (pe,4)
        if nav == 2:
            vn, im, sn = split_mode2(k,etl,pe)
            assert np.array_equal(vn,parts["vol_nav"])
            assert np.array_equal(im,parts["img_lines"])
            assert np.array_equal(sn,parts["shot_nav"])
        report["contracts"].append({"PE":pe,"ETL":etl,"nav":nav,"raw_views":count,"ok":True})
    # Independent direct binary-reader test of the documented aborted file.
    aborted = c.SCANS[c.ABORTED_TAG]
    a, dims, _ = get_mrd_3d4(aborted["mrd"])
    assert not np.any(a)
    assert c.protocol(c.ABORTED_TAG)["start_ticks"] == 0
    try:
        c.images(c.ABORTED_TAG)
    except c.ScanUnavailable:
        pass
    else:
        raise AssertionError("aborted MRD accepted")
    report["aborted"] = {"file":str(aborted["mrd"]),"all_zero":True,"binary_dims":dims,"rejected":True}
    old_cache = {}
    for t in c.TAGS:
        f = c.CACHE / ("img_" + t + ".npz")
        if f.exists():
            with np.load(f) as z:
                old_cache[t] = z["img"].copy()
    for t in c.TAGS:
        p = c.protocol(t)
        a = c.raw(t)
        r = c.view_contract_report(t)
        assert r["ok"]
        assert np.isfinite(a).all()
        diff = read_diffusion(c.header(t))
        assert np.allclose([row["big_delta_us"] for row in p["b_rows"]],diff["big_deltas_us"])
        assert np.allclose([row["small_delta_us"] for row in p["b_rows"]],diff["small_deltas_us"])
        min_line_norm = float("inf")
        for v in range(p["volumes"]):
            for sl in range(p["n_slices"]):
                s = c.split(t,v,sl)
                assert len(np.unique(s["pe_row"])) == p["pe_lines"]
                min_line_norm = min(min_line_norm,float(np.linalg.norm(s["img_lines"],axis=1).min()))
                assert np.all(np.linalg.norm(s["img_lines"],axis=1) > 0)
                if p["nav_on"] == 2:
                    vn, im, sn = split_mode2(a[v,sl],p["etl"],p["pe_lines"])
                    assert np.array_equal(vn,s["vol_nav"])
                    assert np.array_equal(im,s["img_lines"])
                    assert np.array_equal(sn,s["shot_nav"])
        img = c.images_complex(t)
        assert img.shape == (p["volumes"],p["n_slices"],p["pe_lines"],p["no_samples"])
        err = float(np.max(np.abs(img-old_cache[t]))) if t in old_cache else None
        if err is not None:
            assert err < 1e-5 * float(np.abs(img).max())
        ms = c.masks(t)
        assert all(n > 0 for n in ms.counts().values())
        assert not np.any(ms.water & ms.oil)
        assert not np.any(ms.water & ms.background)
        r.update(shape=list(a.shape),min_imaging_line_l2=min_line_norm,previous_cache_max_abs_error=err,
                 mask_pixels=ms.counts(),primary_file=str(c.SCANS[t]["mrd"]),
                 phase_fit_echoes=c.echo_phase_fit(t)["L"] if p["nav_on"] else None)
        report["scans"].append(r)
        print(t,"PASS",a.shape,"old cache maxerr",err,flush=True)
    import offcentre_phase_cal as opc
    for etl in (8,16,32):
        e = np.arange(1,etl+1)
        phase = np.deg2rad(17+3.1*(e-1)-2.4*(-1.)**e)
        phase = np.angle(np.exp(1j*(phase-phase[0])))
        f = opc.fit_ramp(phase)
        assert abs(f["s"]-3.1)<.05 and abs(f["h"]+2.4)<.05
        report["synthetic_phase"].append(dict(ETL=etl,**f))
    g = c.geometry()
    report["geometry"] = g
    report["oil_shift_expected_px"] = c.expected_oil_shift_px(c.REFERENCE_TAG)
    im = c.images(c.REFERENCE_TAG).mean(axis=0)[0]
    ms = c.masks(c.REFERENCE_TAG)
    fig, axes = plt.subplots(1,2,figsize=(10,5),constrained_layout=True)
    for ax in axes:
        ax.imshow(im,cmap="gray",origin="upper",vmin=0,vmax=np.percentile(im,99))
    for name,color in (("water","lime"),("oil","orange"),("ghost","cyan"),("noise","magenta")):
        axes[0].contour(getattr(ms,name),levels=[.5],colors=[color],linewidths=.7)
    axes[0].set_title("Fixed ROI: water lime; oil orange; ghost cyan; noise magenta",fontsize=8)
    Y,X = c._coords(im.shape,35.)
    # Union of anatomical inner tube and displaced oil extent, with common margin.
    axes[1].contour(np.hypot(Y-g["hy"],X-g["hx"])<=g["Rh"],levels=[.5],colors=["yellow"])
    axes[1].contour(np.hypot(Y-g["oy"],X-g["ox"])<=g["ro"],levels=[.5],colors=["orange"])
    axes[1].set_title(f"Inner tube yellow; oil orange\nMeasured displacement {g['oil_dx_px']:.2f} px",fontsize=9)
    for ax in axes: ax.set_axis_off()
    c.FIG.mkdir(parents=True,exist_ok=True)
    fig.savefig(c.FIG/"loader_fixed_masks.png",dpi=180)
    plt.close(fig)
    out=c.ROOT/"runs/oct18_loader_validation.json"
    out.write_text(json.dumps(report,indent=2))
    print("ALL PASS:",len(report["scans"]),"primary acquisitions; report",out)


if __name__ == "__main__":
    run()
