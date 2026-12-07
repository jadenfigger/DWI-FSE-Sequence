"""Joint finite-pulse 90/180 design, with the stock RF timing/area contract.

Real symmetric, amplitude-only waveform. This is a numerical research design,
not a scanner calibration. Reproduce with python examples/design_v184_rf.py.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np
from numba import njit
from scipy.optimize import least_squares
from scipy.integrate import trapezoid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dwfse.vendor_seq import decode

DT = 2e-6
N = 666
HZ_PER_MM = 2130.


@njit(cache=True)
def magnetization(w, offsets, flips):
    """Exact piecewise-constant rotations, including slice-selection offset."""
    out = np.empty((len(flips), len(offsets), 3))
    total = np.sum(w)
    for j in range(len(flips)):
        scale = flips[j] / (360. * total * DT)
        for k in range(len(offsets)):
            z = offsets[k]
            mx, my, mz = 0., 0., 1.
            for v in w:
                x = v*scale
                norm = np.sqrt(x*x+z*z)
                if norm == 0.:
                    continue
                ax, az = x/norm, z/norm
                angle = -2*np.pi*norm*DT
                c, ss = np.cos(angle), np.sin(angle)
                dot = ax*mx+az*mz
                mx, my, mz = (mx*c-az*my*ss+ax*dot*(1-c),
                              my*c+(az*mx-ax*mz)*ss,
                              mz*c+ax*my*ss+az*dot*(1-c))
            out[j, k, 0], out[j, k, 1], out[j, k, 2] = mx, my, mz
    return out


def metrics(w, offsets=None):
    offsets = np.linspace(-5000, 5000, 2001) if offsets is None else offsets
    m = magnetization(w.astype(float), offsets, np.array([90.,180.]))
    exc = np.sqrt(m[0,:,0]**2+m[0,:,1]**2)
    ref = (1-m[1,:,2])/2
    se = exc*ref
    def width(v):
        ii = offsets[v >= v.max()/2]
        return float((ii[-1]-ii[0])/HZ_PER_MM)
    inside = abs(offsets) <= .4*HZ_PER_MM
    outside = abs(offsets) >= .85*HZ_PER_MM
    value = dict(excitation_fwhm_mm=width(exc), refocusing_fwhm_mm=width(ref),
                 spin_echo_fwhm_mm=width(se),
                 excitation_inner_flip_rms_deg=float(np.sqrt(np.mean((np.rad2deg(np.arccos(np.clip(m[0,inside,2],-1,1)))-90)**2))),
                 refocusing_inner_efficiency_mean=float(ref[inside].mean()),
                 outside_excitation_energy=float(trapezoid(np.where(outside,exc**2,0),offsets)),
                 normalized_rf_energy=float(np.sum(w.astype(float)**2)/np.sum(w)**2),
                 peak_dac=float(max(abs(w))), signed_area_dac=float(np.sum(w)))
    return value, (offsets, exc, ref, se)


def main():
    stock = decode(ROOT/'scanner/utilities/rfstd44.seq').frame('3lobe_sinc_3kHz').samples[1:-1].astype(float)
    # Smooth cosine basis, exact reflection symmetry; center-frequency signed
    # area is fixed to the stock pulse at every evaluation.
    t = (np.arange(N)+.5)/N-.5
    envelope=np.cos(np.pi*t)**2
    basis = np.array([envelope*np.cos(2*np.pi*k*t) for k in range(14)]).T
    grid = np.r_[np.linspace(-.40,.40,49), np.linspace(-2.2,-.65,45),np.linspace(.65,2.2,45)]*HZ_PER_MM
    inner = abs(grid)<=.401*HZ_PER_MM
    flips=np.array([90.,180.])
    target_area = stock.sum()
    best = None
    candidates=[]
    # Different transition choices provide independent seeds, not separate
    # excitation/refocusing designs.
    for tbw in (3.2,3.6,4.0,4.4):
        seed = np.sinc(tbw*t)*(.8+.2*np.cos(2*np.pi*t))
        seed *= target_area/seed.sum()
        x0 = np.linalg.lstsq(basis,seed,rcond=None)[0]
        def shape(x):
            w=basis@x
            return w+(target_area-w.sum())*envelope/envelope.sum()
        def residual(x):
            w=shape(x)
            m=magnetization(w,grid,flips)
            # Inner 90-degree flip uniformity and 180-degree inversion/refocus
            # efficiency; explicit outside excitation and refocusing penalties.
            ex=m[0]
            ref=(1-m[1,:,2])/2
            coherent=(ex[:,0]+1j*ex[:,1])*np.exp(1j*2*np.pi*grid*(N*DT/2))
            return np.r_[1.5*coherent[inner].real,1.5*(coherent[inner].imag-1),
                         1.5*ex[inner,2], 2.0*(1-ref[inner]),
                         .9*ex[~inner,0], .9*ex[~inner,1],
                         .9*ref[~inner],
                         .00003*w,
                         .01*np.maximum(abs(w)-2046,0)]
        fit=least_squares(residual,x0,max_nfev=90,ftol=2e-7,xtol=2e-7,gtol=2e-7)
        w=shape(fit.x)
        # Quantize once; exact palindrome survives vendor 12-bit real storage.
        w=(w+w[::-1])/2
        w=np.rint(w).astype(np.int16)
        info,_=metrics(w)
        info.update(seed_tbw=tbw, objective=float(np.sum(residual(fit.x)**2)), evaluations=int(fit.nfev))
        candidates.append(info)
        print(json.dumps(info),flush=True)
        if info['peak_dac'] <= 2047 and (best is None or info['objective']<best[0]):
            best=(info['objective'],w,info)
    if best is None:
        raise RuntimeError('No candidate meets the peak DAC contract')
    _,prototype,selected_info=best
    # The full profile optimum hurt non-CPMG late echoes in the actual PPL.
    # Select a conservative blend using the separate finite-train sweep.
    blend=0.1
    symmetric_stock=(stock+stock[::-1])/2
    mixed=(1-blend)*symmetric_stock+blend*prototype
    w=np.rint(mixed*(target_area/mixed.sum())).astype(np.int16)
    info,_=metrics(w)
    info.update(prototype_metrics=dict(selected_info),prototype_blend_fraction=blend,
                selection='0.1 conservative experimental alternative after B1 interpolation checks exposed losses; validation informed this selection and is not an independent success claim. Stock remains default.')
    base,base_profiles=metrics(stock)
    info.update(stock=base,candidates=candidates,
                description='Joint 90/180 finite-pulse cosine-basis design; amplitude-only symmetric research RF',
                duration_us=1332,dwell_us=2,active_samples=N,
                calibration='Area matched to the stock library; physical RF calibration still required',
                model_limits='Isolated finite pulses, constant selection gradient, no relaxation/B0 in design; train/B1 checks reported separately')
    out=ROOT/'docs/v184'
    out.mkdir(parents=True,exist_ok=True)
    np.savez(out/'rf_design.npz',samples=w,prototype_samples=prototype,metrics_json=np.array(json.dumps(info)))
    (out/'rf_design.json').write_text(json.dumps(info,indent=2)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,3,figsize=(13,3.6))
    ax[0].plot(np.arange(N)*2,stock,label='Stock sinc')
    ax[0].plot(np.arange(N)*2,w,label='Joint profile design')
    for wave,label in ((stock,'Stock'),(w,'Candidate')):
        _,(f,ex,ref,se)=metrics(wave)
        ax[1].plot(f/HZ_PER_MM,ex,label=label+' excitation')
        ax[1].plot(f/HZ_PER_MM,ref,'--',label=label+' refocusing')
        ax[2].plot(f/HZ_PER_MM,se,label=label)
    ax[0].set(xlabel='Time (us)',ylabel='Signed DAC',title='Same duration and signed area')
    ax[1].set(xlabel='Position at stock gradient (mm)',ylabel='Response',xlim=(-2,2),title='Finite-pulse Bloch profiles')
    ax[2].set(xlabel='Position (mm)',ylabel='Excitation x refocusing',xlim=(-2,2),title='Single-path spin-echo profile')
    for a in ax:a.legend(fontsize=7);a.grid(alpha=.2)
    fig.tight_layout();fig.savefig(out/'rf_profiles.png',dpi=160)
    print('Selected',json.dumps(info),flush=True)


if __name__=='__main__':main()
