"""Real AM pair optimization against source-mapped ETL 8/16/32 trains.

SLR seeds are authored by v184_rf_tools.py. This is an independent, constrained
finite-rotation Bloch design (not the Augelli EPG implementation or DIVERSE).
The reduced model is verified against EventBloch before performance claims.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from numba import njit
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dwfse.vendor_seq import decode
from dwfse.ppl.run import map_events
from dwfse.ppl.ledger import build_ledger, adc_middle_times

OUT = ROOT/'docs/v184'
N = 666
DURATION = 1332e-6
AREA = 307705.
PPL = ROOT/'scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl'
PPR = PPL.with_suffix('.ppr')
STOCK = ROOT/'scanner/utilities/rfstd44.seq'


@njit(cache=True)
def rotations(w, offsets, b1, flip, duration):
    """Finite RF rotations, full universal rotation rather than inversion only."""
    result = np.empty((len(offsets),3,3))
    dt = duration/len(w)
    gain = flip/360/(w.sum()*dt)
    for k in range(len(offsets)):
        R = np.eye(3)
        for v in w:
            bx, bz = v*gain*b1[k], offsets[k]
            norm = np.sqrt(bx*bx+bz*bz)
            if norm < 1e-20: continue
            x,z = bx/norm,bz/norm
            c,s = np.cos(-2*np.pi*norm*dt),np.sin(-2*np.pi*norm*dt)
            a=1-c
            Q=np.array([[c+x*x*a,-z*s,x*z*a],[z*s,c,-x*s],[x*z*a,x*s,c+z*z*a]])
            R=Q@R
        result[k]=R
    return result


@njit(cache=True)
def affine_rotations(w, offsets, b1, flip, duration, t1=3., t2=.2):
    """Exact samplewise Bloch rotation and relaxation as an affine map."""
    result = np.empty((len(offsets),4,4))
    dt = duration/len(w)
    gain = flip/360/(w.sum()*dt)
    e1,e2=np.exp(-dt/t1),np.exp(-dt/t2)
    for k in range(len(offsets)):
        R = np.eye(4)
        for v in w:
            bx,bz=v*gain*b1[k],offsets[k]
            norm=np.sqrt(bx*bx+bz*bz)
            if norm>1e-20:
                x,z=bx/norm,bz/norm
                c,s=np.cos(-2*np.pi*norm*dt),np.sin(-2*np.pi*norm*dt)
                a=1-c
                Q=np.eye(4)
                Q[:3,:3]=np.array([[c+x*x*a,-z*s,x*z*a],[z*s,c,-x*s],[x*z*a,x*s,c+z*z*a]])
            else: Q=np.eye(4)
            Q[0,:]*=e2; Q[1,:]*=e2; Q[2,:]*=e1
            Q[2,3]=1-e1
            R=Q@R
        result[k]=R
    return result


@njit(cache=True)
def propagate_state(ex, ref, phases, step_kinds, step_phase, step_e1, step_e2, ny):
    """Apply finite-pulse matrices and exact free-gradient integrals."""
    nc = len(ex)
    state = np.zeros((nc,ny,3)); state[:,:,2]=1.
    adc = np.zeros((np.sum(step_kinds==2),nc),np.complex128)
    irf=0; iadc=0
    for j in range(len(step_kinds)):
        for k in range(nc):
            for y in range(ny):
                ph=step_phase[j,k,y]; c,s=np.cos(ph),np.sin(ph)
                x0,y0=state[k,y,0],state[k,y,1]
                state[k,y,0]=(c*x0-s*y0)*step_e2[j]
                state[k,y,1]=(s*x0+c*y0)*step_e2[j]
                state[k,y,2]=1+(state[k,y,2]-1)*step_e1[j]
        if step_kinds[j]==1:
            phase=phases[irf]; c,s=np.cos(phase),np.sin(phase)
            for k in range(nc):
                R=ex[k] if irf==0 else ref[k]
                for y in range(ny):
                    x0=c*state[k,y,0]+s*state[k,y,1]
                    y0=-s*state[k,y,0]+c*state[k,y,1]
                    z0=state[k,y,2]
                    x1=R[0,0]*x0+R[0,1]*y0+R[0,2]*z0+R[0,3]
                    y1=R[1,0]*x0+R[1,1]*y0+R[1,2]*z0+R[1,3]
                    z1=R[2,0]*x0+R[2,1]*y0+R[2,2]*z0+R[2,3]
                    state[k,y,0]=c*x1-s*y1
                    state[k,y,1]=s*x1+c*y1
                    state[k,y,2]=z1
            irf+=1
        elif step_kinds[j]==2:
            for k in range(nc):
                for y in range(ny):
                    adc[iadc,k]+=(state[k,y,0]+1j*state[k,y,1])/ny
            iadc+=1
    return adc, state


@njit(cache=True)
def propagate(ex, ref, phases, step_kinds, step_phase, step_e1, step_e2, ny):
    return propagate_state(ex,ref,phases,step_kinds,step_phase,step_e1,step_e2,ny)[0]


def source_model(etl, phcor, z, b1, df, ny=8, t1=3., t2=.2):
    """Actual PPL schedule/PE moments, reduced only during constant-gradient RF."""
    it=map_events(PPL,PPR,overrides=dict(nav_on=1,no_disacq=0,no_views=128+etl,
        views_per_seg=etl,no_slices=1,fov_slice_off=[0,0,0],no_diff_acq=1,
        no_experiments=1,chess_on=0,p180_scale=200,phcor0=phcor,
        v183_phmode=0,v184_phase_on=0),max_shots=2,
        stmt_cost_us=0.,expr_costs=True,expr_scale=.8)
    led=build_ledger(it,shot_index=2)
    assert len(led['adc'])==etl and len(led['rf'])==etl+1
    k=led['H']*1000/32767
    ys=((np.arange(ny)+.5)/ny-.5)*(35e-3/128)
    events=[]; phases=[]; rf_offsets=[]
    for i,p in enumerate(led['rf']):
        a=float(p['t'][1]); b=a+DURATION*1e6
        gs=led['G']['S'].value_at((a+b)/2-60)*k
        if led['G']['S'].value_at(a-60)!=led['G']['S'].value_at(b-60):
            raise RuntimeError('Selection gradient changes during RF')
        if led['G']['P'].value_at(a-60)!=0 or led['G']['P'].value_at(b-60)!=0:
            raise RuntimeError('Unexpected phase gradient during RF')
        rf_offsets.append(gs*z+df)
        phases.append(np.deg2rad(p['phase_deg']))
        events.append((a,1,b))
    for _,t in adc_middle_times(it,led): events.append((t,2,t))
    events.sort()
    prev=events[0][0]
    free=[]; kinds=[];e1=[];e2=[]
    for t,kind,end in events:
        d=(t-prev)*1e-6
        a=led['G']['S'].integral(prev-60,t-60)*1e-6*k
        b=led['G']['P'].integral(prev-60,t-60)*1e-6*k
        free.append(-2*np.pi*(a*z[:,None]+b*ys[None,:]+df[:,None]*d))
        e1.append(np.exp(-d/t1)); e2.append(np.exp(-d/t2))
        kinds.append(kind);prev=end
    for off in rf_offsets[1:]:
        if not np.allclose(off,rf_offsets[0],atol=1e-12):
            raise RuntimeError('Pulse roles have different selection gradients')
    return dict(etl=etl,phcor=phcor,z=z,b1=b1,df=df,offsets=rf_offsets[0],
        phases=np.array(phases),kinds=np.array(kinds),free=np.array(free),
        e1=np.array(e1),e2=np.array(e2),ny=ny,t1=t1,t2=t2)


def evaluate(ex,ref,model):
    rex=affine_rotations(ex,model['offsets'],model['b1'],90.,DURATION,model['t1'],model['t2'])
    rref=affine_rotations(ref,model['offsets'],model['b1'],180.,DURATION,model['t1'],model['t2'])
    return propagate(rex,rref,model['phases'],model['kinds'],model['free'],model['e1'],model['e2'],model['ny'])


def evaluate_final(ex,ref,model):
    rex=affine_rotations(ex,model['offsets'],model['b1'],90.,DURATION,model['t1'],model['t2'])
    rref=affine_rotations(ref,model['offsets'],model['b1'],180.,DURATION,model['t1'],model['t2'])
    return propagate_state(rex,rref,model['phases'],model['kinds'],model['free'],model['e1'],model['e2'],model['ny'])


def quantize(w, *, require_representable=True):
    w=w*AREA/w.sum()
    q=np.rint(w).astype(np.int32)
    # Correct sub-DAC area rounding at small-amplitude samples, never clip.
    delta=int(AREA-q.sum())
    order=np.argsort(abs(q))
    for i in order[:abs(delta)]: q[i]+=int(np.sign(delta))
    if require_representable and abs(q).max()>2047:
        raise ValueError('Peak RF exceeds the 12-bit contract')
    return q.astype(np.int16) if require_representable else q


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=Path,required=True)
    parser.add_argument('--max-nfev',type=int,default=60)
    parser.add_argument('--resume',type=Path)
    args=parser.parse_args()
    seed=np.load(args.seed)
    ex0=np.array(seed['excitation_samples'],float)
    ref0=np.array(seed['refocusing_samples'],float)
    stock=decode(STOCK).frame('3lobe_sinc_3kHz').samples[1:-1].astype(float)
    # Smooth low-order AM perturbations, independently verify all 666 RF cells.
    # Full stopband coverage and neighbor Mz are required: an in-slice-only
    # objective previously admitted severe off-slice saturation sidebands.
    design_points=192
    t=(np.arange(design_points)+.5)/design_points-.5
    tt=(np.arange(N)+.5)/N-.5
    # Area is represented as mean DAC so design-grid size cannot change gain.
    ex0=np.interp(t,tt,ex0);ex0*=AREA/N/ex0.mean()
    ref0=np.interp(t,tt,ref0);ref0*=AREA/N/ref0.mean()
    def make_basis(times):
        envelope=np.cos(np.pi*times)**2
        basis=np.array([np.cos(2*np.pi*k*times) for k in range(1,6)]+
                       [np.sin(2*np.pi*k*times) for k in range(1,4)]).T
        basis*=150*envelope[:,None]
        return basis-envelope[:,None]*basis.sum(axis=0)/envelope.sum()
    basis=make_basis(t);fullbasis=make_basis(tt);nb=basis.shape[1]
    zz=np.r_[np.linspace(-.5,.5,41),np.linspace(-4.,-.7,34),np.linspace(.7,4.,34)]*1e-3
    b1_grid=[.8,.9,1.,1.1,1.2]
    z=np.tile(zz,len(b1_grid));b1=np.repeat(b1_grid,len(zz));df=np.zeros_like(z)
    models=[source_model(e,p,z,b1,df) for e in (8,16,32) for p in (0,200)]
    target=[]
    # Ideal central-slice rotation, with finite pulse's half-gradient evolution.
    # Use ideal on-resonant pulse profile as a phase reference from each actual
    # train, but optimize against attainable stock signal wherever it is higher.
    baseline_runs=[evaluate_final(stock,stock,m) for m in models]
    baselines=[r[0] for r in baseline_runs]
    baseline_mz=[r[1][:,:,2].mean(axis=1) for r in baseline_runs]
    inner=abs(z)<.431e-3
    signal_slice=abs(zz)<.501e-3
    outside=abs(z)>.699e-3
    neighbors=(abs(z)>=2.299e-3)&(abs(z)<=3.301e-3)
    for m,base in zip(models,baselines):
        # Center provides per-echo phase/relaxation reference at each B1.
        ideal=np.empty_like(base)
        for ib in range(len(b1_grid)):
            center_curve=base[:,ib*len(zz)+np.argmin(abs(zz))]
            ideal[:,ib*len(zz):(ib+1)*len(zz)]=center_curve[:,None]
        target.append(ideal)
    energies0=np.array([np.mean(ex0**2),np.mean(ref0**2)])
    def shape(x):return ex0+basis@x[:nb],ref0+basis@x[nb:]
    calls=[0]
    def residual(x):
        ex,ref=shape(x); parts=[]
        for m,want,stock_signal,stock_mz in zip(models,target,baselines,baseline_mz):
            got,state=evaluate_final(ex,ref,m)
            # Equal ETL weighting: a long train cannot swamp the short one.
            a=(got[:,inner]-want[:,inner])/np.sqrt(m['etl']*inner.sum())
            parts.extend([a.real.ravel(),a.imag.ravel()])
            b=got[:,outside]/np.sqrt(m['etl']*outside.sum())
            parts.extend([.35*b.real.ravel(),.35*b.imag.ravel()])
            # Explicit protection against deep coherent-signal holes across
            # every ETL/B1/phase and echo. Profile-only objectives can improve
            # apparent flatness while destroying a late non-CPMG echo.
            gs=got.reshape(m['etl'],len(b1_grid),len(zz))[:,:,signal_slice].mean(axis=2)
            ss=stock_signal.reshape(m['etl'],len(b1_grid),len(zz))[:,:,signal_slice].mean(axis=2)
            deficit=np.maximum(.98*abs(ss)-abs(gs),0)/np.maximum(abs(ss),.08)
            parts.append(20*deficit.ravel()/np.sqrt(deficit.size))
            mz=state[:,:,2].mean(axis=1)
            mz_deficit=np.maximum(stock_mz[neighbors]-mz[neighbors]-.002,0)
            parts.append(5*mz_deficit/.02/np.sqrt(mz_deficit.size))
        for w,energy in zip((ex,ref),energies0):
            parts.append(np.maximum(abs(w)-2040,0)/50)
            parts.append(np.array([max(np.mean(w*w)/energy-1.12,0)*2]))
        parts.append(.003*x)
        calls[0]+=1
        return np.concatenate(parts)
    x0=np.zeros(2*nb) if args.resume is None else np.load(args.resume)['coefficients']
    initial=float(np.sum(residual(x0)**2))
    fit=least_squares(residual,x0,max_nfev=args.max_nfev,diff_step=1e-3,
        ftol=3e-5,xtol=3e-5,gtol=3e-5)
    np.savez(OUT/'pair_research/train_fit_checkpoint.npz', coefficients=fit.x,
        objective_initial=initial, objective_final=float(np.sum(residual(fit.x)**2)))
    exbase=np.interp(tt,t,ex0);exbase*=AREA/exbase.sum()
    refbase=np.interp(tt,t,ref0);refbase*=AREA/refbase.sum()
    ex=quantize(exbase+fullbasis@fit.x[:nb])
    ref=quantize(refbase+fullbasis@fit.x[nb:])
    info=dict(status='Research RF pair; scanner qualification pending',
        method='Real-AM finite-rotation source-train least squares; independent implementation with separately benchmarked SLR and stock seeds',
        duration_us=1332,dwell_us=2,samples=666,etls=[8,16,32],
        objective_initial=initial,objective_final=float(np.sum(residual(fit.x)**2)),
        nfev=fit.nfev,residual_calls=calls[0],
        training_b1=b1_grid,training_b0_hz=[0],phase_settings=[0,200],
        design_grid_points=design_points,validation_required_at_export_grid=666,
        stopband_model_range_mm=[-4,4],neighbor_bands_mm=[[-3.3,-2.3],[2.3,3.3]],
        perturbation_basis='cos-squared-envelope, area-preserving, 5 cosines and 3 sines per pulse',
        snr_penalty_target_relative_to_stock=.98,
        snr_penalty_is_not_a_guaranteed_constraint=True,
        t1_s=3.,t2_s=.2,
        limits=['Affine RF matrices include exact per-dwell rotation followed by relaxation, matching EventBloch',
        'Single first imaging train from equilibrium; no navigator-history or adjacent-slice propagation',
        'Training B1 and all three ETLs inform selection; not held-out validation',
        'B0, B1 interpolation and source-grid agreement checked by separate validator'],
        seed_path=str(args.seed),seed_sha256=hashlib.sha256(args.seed.read_bytes()).hexdigest())
    for name,w in [('excitation',ex),('refocusing',ref)]:
        info[name]=dict(signed_area=int(w.sum()),peak_dac=int(abs(w).max()),
            energy=float(np.sum(w.astype(float)**2)),relative_stock_energy=float(np.sum(w.astype(float)**2)/np.sum(stock**2)))
    np.savez(OUT/'rf_pair_design.npz',excitation_samples=ex,refocusing_samples=ref,
        seed_excitation_samples=quantize(exbase,require_representable=False),
        seed_refocusing_samples=quantize(refbase,require_representable=False),
        initial_coefficients=x0,optimized_coefficients=fit.x,metrics_json=np.array(json.dumps(info)))
    (OUT/'rf_pair_design.json').write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps(info,indent=2),flush=True)


if __name__=='__main__':main()
