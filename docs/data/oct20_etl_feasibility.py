"""Recent navigator echo-envelope estimates and ETL24/32 source feasibility.

Read-only raw MRD/PPR/PPL inputs. Outputs are apparent train-decay diagnostics,
not T2* measurements or quantitative tissue T2 maps.
"""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.optimize import least_squares
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA = Path(__file__).resolve().parent
ROOT = DATA.parents[1]
FIG = ROOT / "docs/figures/etl_feasibility_2026-10-20"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(DATA))
from oct12_load import load
from oct12_nav_common import centre_slice, outer_noise_power, echo_stats, readout_projection
from oct12_nav_adc import column_sets, two_component_templates, two_comp_fit
from dwfse.ppl.run import map_events, sha256
from dwfse.ppl.ppr import read_ppr
from examples.validate_v182_v1912 import NOMINAL


def fit_decay(amp, esp, first_echo=2):
    """Unweighted signal-domain monoexponential; exclude echo1 transient."""
    t = np.arange(len(amp), dtype=float) * esp
    y = np.asarray(amp) / amp[0]
    use = np.arange(len(amp)) >= first_echo-1
    opt = least_squares(lambda p: p[0]*np.exp(-t[use]/p[1])-y[use],
                        [1, 80], bounds=([0, 1], [10, 5000]))
    a, tau = opt.x
    pred = a*np.exp(-t/tau)
    r2 = 1-float(np.sum((y[use]-pred[use])**2)/np.sum((y[use]-y[use].mean())**2))
    return {"first_fit_echo": first_echo, "last_fit_echo": len(amp),
            "A_relative_to_echo1": float(a), "Tapp_ms": float(tau), "R2": r2,
            "observed_echo_ratios": y.tolist(),
            "extrapolated_relative_to_echo1": {
                str(e): float(a*np.exp(-(e-1)*esp/tau)) for e in (16,24,32)},
            "scope": "apparent projection/template decay; monoexponential extrapolation beyond observed echoes"}


def analyze_scans():
    out = {}
    # Latest stock v1.83 ex-vivo and latest in-vivo acquired scans on Oct12.
    for key, sample in (("iF", "in vivo"), ("Q1", "ex vivo")):
        s = load(key)
        sl = centre_slice(s)
        noise, _ = outer_noise_power(s)
        whole = echo_stats(s["navs"][0, sl], noise)["amp"]
        item = {"scan": str(s["folder"].name), "raw_MRD": str(s["mrd"].relative_to(ROOT)),
                "MRD_sha256": s["mrd_sha256"], "sample": sample, "slice_z_mm": s["offsets_mm"][sl],
                "b": float(s["b"][0]), "TE_ms": s["te"], "ESP_ms": s["esp"], "ETL": s["L"],
                "slice_thickness_mm": s["thickness_mm"], "TR_ms": s["tr"],
                "whole_projection": fit_decay(whole, s["esp"]),
                "fit_sensitivity_whole_projection": [fit_decay(whole,s["esp"],first) for first in (1,3)]}
        if key == "Q1":
            # Reuse existing complex navigator/template decomposition. The
            # projection alone is not tissue localized; this adds assumptions.
            cs = column_sets(s, sl)
            pbs, brain, *_ = two_component_templates(s, sl, cs)
            T = np.column_stack((pbs, brain))
            cols = np.flatnonzero(cs["tube"].sum(0) > 1)
            P = readout_projection(s["navs"][0, sl])
            coeff, se, resid = two_comp_fit(P,T,noise/s["nsamp"],cols)
            amp = abs(coeff[:,1])
            item["brain_template"] = fit_decay(amp,s["esp"])
            item["brain_template_sensitivity"] = [fit_decay(amp,s["esp"],first) for first in (1,3)]
            item["PBS_template"] = fit_decay(abs(coeff[:,0]),s["esp"])
            item["template_residual_energy_fraction"] = resid
            item["template_condition_number"] = float(np.linalg.cond(T[cols]))
            item["template_assumption"] = "fixed complex brain/PBS projection shapes from encoded baseline/high-b masks"
            item["high_b_sensitivity"] = []
            for v in np.flatnonzero(s["b"] == 3000):
                a = echo_stats(s["navs"][v,sl],noise)["amp"]
                f = fit_decay(a,s["esp"])
                f.update(b=3000,direction=s["vec"][v].tolist())
                item["high_b_sensitivity"].append(f)
        else:
            # Fixed central brain columns still integrate scalp/other tissue
            # along PE; explicitly do not label this a brain-only signal.
            mask = np.load(DATA / "oct12_roi_masks.npz")["iv_brain"]
            cols = np.flatnonzero(mask.sum(0) > 0)
            P = readout_projection(s["navs"][0,sl])
            amp = np.sqrt(np.maximum((abs(P[:,cols])**2).sum(1)-len(cols)*noise/s["nsamp"],0))
            item["brain_column_projection_mixed"] = fit_decay(amp,s["esp"])
        out[key] = item
    return out


def source_checks():
    folder = ROOT / "experiments/2026-10-20_invivo_full_scan/FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0"
    candidates = list(folder.glob("*.ppr"))
    if len(candidates) != 1:
        raise ValueError(f"expected one current full-scan PPR, got {candidates}")
    ppr = candidates[0]
    p,_ = read_ppr(ppr)
    ppl = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
    results = []
    for etl, pe, tr in ((16,128,2000),(24,128,2000),(24,120,2000),
                         (24,96,2000),(24,144,0),(32,128,2000),(32,128,0)):
        raw = pe+etl
        override = {"views_per_seg": etl,"no_views": raw,
                    "gp_init_var": int(-(raw/2)*32767/(40*.0025*p["grad_var"][0])),
                    "tr": tr,"no_diff_acq":1,"no_experiments":1,"no_disacq":0,
                    "sm_delta":5000,"acq_b":[6000],"acq_deltas":[45000],
                    "acq_small_deltas":[0],"acq_x":[1000],"acq_y":[0],"acq_z":[0]}
        it = map_events(ppl,ppr,overrides=override,max_shots=1,rf_latency_us=3,**NOMINAL)
        val = lambda n: it.vars[n].value if n in it.vars else None
        results.append({"ETL":etl,"imaging_PE":pe,"raw_views":raw,
                        "requested_TR_ms":tr,"resolved_TR_ms":val("tr"),
                        "ADC_count":len(it.adc),"messages":[x[1].strip() for x in it.out],
                        "flag_counts":{k:sum(f["kind"]==k for f in it.flags) for k in sorted(set(f["kind"] for f in it.flags))}})
    return {"ppr":str(ppr.relative_to(ROOT)),"PPR_sha256":sha256(ppr),
            "PPL_sha256":sha256(ppl),"scope":"one-row first-shot probes, seven slices; no complete modified-protocol qualification",
            "cases":results}


def figure(scans):
    FIG.mkdir(parents=True,exist_ok=True)
    fig,axes = plt.subplots(1,2,figsize=(11,4.2),layout="constrained")
    for ax,key,title,field in zip(axes,("iF","Q1"),("In vivo: latest iF","Ex vivo: latest stock Q1"),
                                  ("whole_projection","brain_template")):
        item=scans[key]; fit=item[field]; esp=item["ESP_ms"]
        measured=np.arange(1,item["ETL"]+1); future=np.arange(1,33)
        y=fit["A_relative_to_echo1"]*np.exp(-(future-1)*esp/fit["Tapp_ms"])
        ax.semilogy(measured,fit["observed_echo_ratios"],"o",label="Measured navigator")
        ax.semilogy(future[:item["ETL"]],y[:item["ETL"]],"-",color="tab:blue",label="Apparent decay fit")
        ax.semilogy(future[item["ETL"]-1:],y[item["ETL"]-1:],"--",color="tab:blue",label="Extrapolation")
        ax.axvspan(item["ETL"],32,color="gray",alpha=.09)
        ax.axvline(24,color="gray",lw=.8);ax.axvline(32,color="gray",lw=.8)
        if key=="Q1":
            ax.semilogy(measured,item["whole_projection"]["observed_echo_ratios"],"s",color="tab:orange",label="Whole tube (PBS mixture)")
        ax.set(title=f"{title}\nApparent decay {fit['Tapp_ms']:.1f} ms; ESP 11 ms",
               xlabel="Echo number",ylabel="Amplitude / measured echo 1",xlim=(.5,32.5),ylim=(1e-4,1.3))
        ax.grid(alpha=.2);ax.legend(fontsize=8,loc="lower left")
    fig.savefig(FIG / "navigator_decay.png",dpi=170)
    plt.close(fig)


def main():
    scans=analyze_scans()
    report={"question":"ETL24/32 feasibility from recent navigators",
            "T2star_status":"not identifiable from these refocused, spatially encoded navigator readouts",
            "method":"signal-domain monoexponential apparent echo-train fits; echoes2..L; no offset term",
            "scans":scans,"source_checks":source_checks(),
            "limitations":["Not intrinsic tissue T2 or T2*; RF pathways, B1 and slice profiles affect the train.",
                           "In-vivo navigator is a mixed head projection, not localized brain voxels.",
                           "Ex-vivo brain estimate uses an assumed complex brain/PBS template decomposition.",
                           "ETL24/32 signals are extrapolations beyond measured ETL16/8, not acquired echoes.",
                           "Low-b decay does not establish b6000 SNR, ghosting or MADI equivalence.",
                           "Recorded v1.83 scans use p180_scale185; today's source/PPR uses200."]}
    (DATA / "oct20_etl_feasibility.json").write_text(json.dumps(report,indent=2)+"\n")
    figure(scans)
    for k,s in scans.items():
        field="brain_template" if k=="Q1" else "whole_projection"
        print(k,field,s[field]["Tapp_ms"],s[field]["extrapolated_relative_to_echo1"])
    print(json.dumps(report["source_checks"]["cases"],indent=2))


if __name__=="__main__":main()
