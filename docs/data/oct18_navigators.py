"""T7 navigator physical-layout and explicit correction audit (raw data read only).

Run: python docs/data/oct18_navigators.py
Outputs JSON, CSV, Markdown, NPZ and figures. No scan-folder/recon modifications.
"""
from pathlib import Path
import contextlib
import csv
import io
import json
import struct
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import ndimage

import oct18_common as c
import bare_bones_recon_fse as recon
from shot_navigator import split_mode2, correct_shot_phase

OUT = c.ROOT / 'docs/data'
FIG = c.FIG
RUN = c.ROOT / 'runs/oct18_navigators'
TAGS = c.groups()['T7']
MODES = {
    'off': ('off', 'off', True),
    'volume_deramp_amp': ('deramp', 'off', False),
    'volume_deramp_phase': ('deramp', 'off', True),
    'volume_flatten_phase': ('flatten', 'off', True),
    'shot_constant': ('off', 'constant', True),
    'shot_linear': ('off', 'constant+linear', True),
    'combined_deramp_shot': ('deramp', 'constant+linear', True),
}


def fft(k):
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k)))


def binary_dims(path):
    with open(path, 'rb') as f:
        ns, nv, nv2, nsl = struct.unpack('<4i', f.read(16))
        f.seek(152)
        necho, nexp = struct.unpack('<2i', f.read(8))
    return [nexp, necho, nsl, nv2, nv, ns]


def metrics(img, masks):
    w = c.roi_mean(img, masks.water)
    sig = c.noise_sigma_corners(img)
    cm = ndimage.center_of_mass(img * masks.object)
    return dict(water=w, oil=c.roi_mean(img, masks.oil),
                corner_sigma=sig, water_snr_corner=w/sig,
                ghost_mean_pct=100*c.ghost_ratio(img, masks),
                ghost_excess_rms_pct=100*c.ghost_ratio(img, masks, True),
                water_cv_pct=100*c.roi_std(img,masks.water)/w,
                centre_y_px=cm[0], centre_x_px=cm[1])


def reconstruction(tag, volume_mode, shot_mode, phase):
    """Same correction functions/order/FFT as run_recon, with explicit settings."""
    p = c.protocol(tag)
    out = np.empty_like(c.images_complex(tag))
    qa = []
    corr_ranges = []
    for v in range(p['volumes']):
        for sl in range(p['n_slices']):
            s = c.split(tag,v,sl)
            k = s['img_lines'].copy()
            if p['nav_on'] == 2:
                k, q = correct_shot_phase(k, s['shot_nav'], p['etl'], shot_mode)
                q.update(volume=v, slice=sl, z_mm=p['slice_offsets_mm'][sl])
                qa.append(q)
            ks = np.zeros_like(s['kspace'])
            ks[s['pe_row']] = k
            if p['nav_on'] and volume_mode != 'off':
                amp, ph, _ = recon.nav_envelope(c.raw(tag)[v,sl], p['etl'])
                corr = recon.nav_correction(amp,ph,s['echo'],s['pe_row'],p['pe_lines'],
                                            volume_mode,phase,.01,p['pe_order'])
                ks[s['pe_row']] *= corr[:,None]
                corr_ranges.append(dict(volume=v,slice=sl,min_abs=float(abs(corr).min()),
                                        max_abs=float(abs(corr).max())))
            out[v,sl] = fft(ks)
    # Independently run the public entry point against every mode to catch assembly errors.
    names = ['save_images_mode','save_nifti','nav_mode','shot_nav_mode','nav_print','nav_apply_phase','nav_eps']
    saved = {n:getattr(recon,n) for n in names}
    recon.save_images_mode, recon.save_nifti, recon.nav_print = None,False,'off'
    recon.nav_mode,recon.shot_nav_mode,recon.nav_apply_phase,recon.nav_eps = volume_mode,shot_mode,phase,.01
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            check = recon.run_recon(c.SCANS[tag]['mrd'],output_dir=RUN/'checks'/tag)
    finally:
        for n,x in saved.items(): setattr(recon,n,x)
    actual = np.transpose(check['image'],(3,2,0,1))
    error = float(np.max(np.abs(abs(out)-actual))/max(float(actual.max()),1e-30))
    assert error < 2e-7, (tag,volume_mode,shot_mode,error)
    return out, qa, corr_ranges, error


def main():
    for d in (OUT,FIG,RUN): d.mkdir(parents=True,exist_ok=True)
    rows, contracts, qa_all, validations, images = [],[],{},[],{}
    base = c.masks(TAGS[0])
    for tag in TAGS:
        p, raw = c.protocol(tag), c.raw(tag)
        dims = binary_dims(c.SCANS[tag]['mrd'])
        assert dims == [p['volumes'],1,p['n_slices'],1,p['no_views_raw'],p['no_samples']]
        cc = dict(tag=tag,physical_dimensions=dims,embedded_raw_views=p['no_views_raw'],
                  embedded_views_per_segment=p['views_per_seg'],imaging_etl=p['etl'],
                  fov_mm=p['fov_mm'],pixel_mm=p['fov_mm']/p['no_samples'],
                  reconstructed_shape=list(c.images(tag).shape),slice_offsets_mm=p['slice_offsets_mm'],
                  b_per_volume=p['b_per_volume'],blocks=[])
        for v in range(p['volumes']):
            for sl in range(p['n_slices']):
                s = c.split(tag,v,sl)
                assert np.array_equal(np.sort(s['pe_row']),np.arange(128))
                if p['nav_on']==2:
                    vn,im,sn = split_mode2(raw[v,sl],16,128)
                    assert np.array_equal(im,s['img_lines']) and np.array_equal(vn,s['vol_nav']) and np.array_equal(sn,s['shot_nav'])
                norms = np.linalg.norm(s['img_lines'],axis=1)
                shotnorms = np.linalg.norm(s['img_lines'].reshape(8,16,128),axis=(1,2))
                cc['blocks'].append(dict(volume=v,slice=sl,z_mm=p['slice_offsets_mm'][sl],
                    imaging_lines=128,unique_assigned_pe=128,zero_imaging_lines=int((norms==0).sum()),
                    finite=bool(np.isfinite(raw[v,sl]).all()),nonzero_raw_lines=int(np.count_nonzero(np.linalg.norm(raw[v,sl],axis=1))),
                    imaging_shot_l2=shotnorms.tolist(),last_shot_to_first_l2=float(shotnorms[-1]/shotnorms[0]),
                    min_imaging_line_l2=float(norms.min()),max_imaging_line_l2=float(norms.max()),
                    pe_min=int(s['pe_row'].min()),pe_max=int(s['pe_row'].max()),
                    outer_pe_line_l2=[float(np.linalg.norm(s['kspace'][i])) for i in (0,1,126,127)],
                    volume_nav_phase_fit=c.echo_phase_fit(tag,v,sl)))
        contracts.append(cc)
        mode_names = ['off'] if p['nav_on']==0 else list(MODES)
        if p['nav_on']==1:
            mode_names = ['off','volume_deramp_amp','volume_deramp_phase','volume_flatten_phase']
        qa_all[tag] = {}
        for mode in mode_names:
            vol,shot,phase = MODES[mode]
            im,qa,ranges,err = reconstruction(tag,vol,shot,phase)
            images[tag,mode] = abs(im)
            qa_all[tag][mode] = dict(shot_qa=qa,volume_correction_abs=ranges)
            validations.append(dict(tag=tag,mode=mode,max_relative_run_recon_error=err))
            for v in range(p['volumes']):
                for sl in range(p['n_slices']):
                    row=dict(tag=tag,mode=mode,volume=v,slice=sl,z_mm=p['slice_offsets_mm'][sl],b=p['b_per_volume'][v],
                             volume_correction=vol,shot_correction=shot,phase_correction=phase,**metrics(abs(im[v,sl]),base))
                    if p['no_diff_acq']==1:
                        sigma=c.repeat_noise(abs(im[0,sl]),abs(im[1,sl]),base.water)
                        row.update(repeat_sigma_water=sigma,water_snr_repeat=row['water']/sigma)
                    else: row.update(repeat_sigma_water=None,water_snr_repeat=None)
                    off=images[tag,'off'][v,sl]
                    row['water_change_vs_off_pct']=100*(row['water']/c.roi_mean(off,base.water)-1)
                    row['image_nrmse_vs_off_pct']=100*float(np.linalg.norm(abs(im[v,sl])-off)/np.linalg.norm(off))
                    if p['nav_on']==2:
                        q=next(q for q in qa if q['volume']==v and q['slice']==sl)
                        row['shot_applied_mask']=''.join('1' if e['applied'] else '0' for e in q['Estimates'])
                        row['shot_rejected_mask']=''.join('0' if e['applied'] else '1' for e in q['Estimates']) if shot!='off' else 'n/a'
                    else: row.update(shot_applied_mask='n/a',shot_rejected_mask='n/a')
                    rows.append(row)
        print(tag, 'complete',flush=True)
    # Off/on image panels retain common absolute intensity scaling for each row.
    fig,axes=plt.subplots(3,4,figsize=(12,9),constrained_layout=True)
    panel=[[(t,'off',0,0) for t in TAGS[:3]]+[(TAGS[3],'off',0,1)],
           [(TAGS[2],m,0,0) for m in ['off','volume_deramp_phase','shot_linear','combined_deramp_shot']],
           [(TAGS[3],m,1,1) for m in ['off','volume_deramp_phase','shot_linear','combined_deramp_shot']]]
    for ri,panels in enumerate(panel):
        for ax,(tag,mode,v,sl) in zip(axes[ri],panels):
            vmax=np.percentile(images[tag,'off'][v,sl],99.5)
            ax.imshow(images[tag,mode][v,sl],cmap='gray',vmin=0,vmax=vmax,extent=[-17.5,17.5,-17.5,17.5])
            ax.set_title(f"{tag.replace('test7_','').replace('_stock','')}\n{mode}; b{c.protocol(tag)['b_per_volume'][v]:g}",fontsize=9)
            ax.set_xlabel('Readout (mm)');ax.set_ylabel('Phase encode (mm)')
    fig.savefig(FIG/'oct18_navigators_off_on.png',dpi=160);plt.close(fig)
    # All wide-challenge physical slices and both rows, corrected and off.
    tag='test7_nav2_wide_lowhigh_stock'
    fig,axes=plt.subplots(4,3,figsize=(10,12),constrained_layout=True)
    for ri,(v,mode) in enumerate([(0,'off'),(0,'volume_deramp_phase'),(1,'off'),(1,'volume_deramp_phase')]):
        for sl,ax in enumerate(axes[ri]):
            vmax=np.percentile(images[tag,'off'][v,sl],99.5)
            ax.imshow(images[tag,mode][v,sl],cmap='gray',vmin=0,vmax=vmax,extent=[-17.5,17.5,-17.5,17.5])
            ax.set_title(f"b{c.protocol(tag)['b_per_volume'][v]:g}, z={c.protocol(tag)['slice_offsets_mm'][sl]:+g} mm\n{mode}")
            ax.set_xlabel('Readout (mm)');ax.set_ylabel('Phase encode (mm)')
    fig.savefig(FIG/'oct18_navigators_wide.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(11,8),constrained_layout=True)
    for tag in TAGS:
        p=c.protocol(tag)
        if not p['nav_on']:continue
        sl=int(np.argmin(abs(np.array(p['slice_offsets_mm']))))
        for v in range(p['volumes']):
            amp,ph,_=recon.nav_envelope(c.raw(tag)[v,sl],16)
            label=f"{tag.replace('test7_','').replace('_stock','')} v{v+1}"
            axes[0,0].plot(np.arange(1,17),amp,label=label)
            axes[0,1].plot(np.arange(1,17),np.rad2deg(ph),label=label)
            if p['nav_on']==2:
                q=qa_all[tag]['shot_linear']['shot_qa']
                q=next(x for x in q if x['volume']==v and x['slice']==sl)
                axes[1,0].plot(np.arange(1,9),[np.degrees(x['constant_rad']) for x in q['Estimates']],label=label)
                axes[1,1].plot(np.arange(1,9),[x['navigator_snr'] for x in q['Estimates']],label=label)
    for ax,title,xlabel in zip(axes.flat,['Volume navigator amplitude','Volume navigator wrapped phase (degrees)','Shot navigator fitted constant (degrees)','Shot navigator projection SNR'],['Echo','Echo','Imaging shot','Imaging shot']):
        ax.set_title(title);ax.set_xlabel(xlabel);ax.legend(fontsize=6);ax.grid(alpha=.25)
    fig.savefig(FIG/'oct18_navigators_diagnostics.png',dpi=160);plt.close(fig)
    with (OUT/'oct18_navigators.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    np.savez_compressed(RUN/'comparison_images.npz',**{f'{t}__{m}':im for (t,m),im in images.items()})
    result=dict(contracts=contracts,metrics=rows,correction_qa=qa_all,run_recon_checks=validations,
        masks=dict(reference=c.REFERENCE_TAG,geometry=base.geom,counts=base.counts()),
        methods=dict(volume='nav_envelope L2 amplitudes relative to echo1; deramp smooth |ky| target, Wiener eps=.01; optional DC-sum phase conjugation; flatten target=1 diagnostic',
                     shot='strongest projection SNR reference; 15% peak intersection; weighted phase unwrap LS constant+linear in readout hybrid space, or circular weighted constant; SNR>=3, coherence>=.65, >=8 pixels; rejected unchanged',
                     noise='corner sqrt(mean(magnitude^2)/2); centered-repeat SD(diff water)/sqrt(2); fixed T6_OFF masks',
                     limits='MRD has raw echoes, not per-echo measured PE metadata. Complete distinct physical encoding cannot be proved from nonzero lines plus intended PE assignment alone; no console playback/status log supplied. Stationary phantom does not test motion correction.'))
    (OUT/'oct18_navigators.json').write_text(json.dumps(result,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item()))
    make_fragment(result)


def make_fragment(result):
    rows=result['metrics']
    def select(tag,mode='off'):
        return [r for r in rows if r['tag']==tag and r['mode']==mode]
    lines=['## T7: navigator acquisition and explicit correction','',
        'Purpose: reproduce the previous mode2 abort challenge, verify complete physical raw volumes and image geometry, then evaluate correction on/off consistently. All automatic/primary comparisons use volume and shot correction OFF.','',
        'Binary MRD dimensions independently confirm nav0 = 128 raw views / segment16, nav1 = 144 /16, and nav2 = 153 /17. Both centered nav2 repeats and all six wide low/high-b slice-volumes contain every expected nonzero raw echo. Mode2 splits as a leading17-view volume train plus eight17-view imaging blocks; each imaging block contributes16 PE lines and one shot navigator. The reconstruction has128 imaging rows, assigns each PE row0–127 exactly once, and retains the final shot and both outer PE edges. All cases reconstruct128×128 at35×35 mm (0.27344 mm pixels); wide slices are−2.8,0,+2.8 mm.','',
        '**Operational result: PASS for stored raw completeness, split contract and geometry.** This establishes successful physical acquisition where v1.83 aborted. MRD lacks measured per-echo PE labels and console playback/status evidence; nonzero raw lines plus the intended PE map cannot independently certify analog gradient playback or clear active-matrix/channel warnings. Motion-correction effectiveness remains untested in this stationary phantom.','',
        '| Centered b10 mode (correction off) | Water mean | Corner SNR | Repeat SNR | Mean ghost/water | Excess RMS ghost/water |','|---|---:|---:|---:|---:|---:|']
    for tag in TAGS[:3]:
        rr=select(tag)
        mean=lambda key:np.mean([r[key] for r in rr])
        lines.append(f"| {tag.replace('test7_','').replace('_stock','')} | {mean('water'):.2f} | {mean('water_snr_corner'):.1f} | {mean('water_snr_repeat'):.1f} | {mean('ghost_mean_pct'):.2f}% | {mean('ghost_excess_rms_pct'):.2f}% |")
    lines += ['', 'Each centered mode has two sequential repeats. Corner SNR includes any background artifacts; repeat SNR includes drift/misalignment and is only a two-repeat estimate. The fixed water annulus excludes walls and the shifted oil crescent.','',
              '| Centered b10 dataset | Explicit correction | Water change vs same raw OFF | Mean ghost/water | Excess RMS ghost/water | Repeat SNR | Shot masks (1=applied) |','|---|---|---:|---:|---:|---:|---|']
    for tag in TAGS[1:3]:
        for mode in ('off','volume_deramp_amp','volume_deramp_phase','volume_flatten_phase','shot_constant','shot_linear','combined_deramp_shot'):
            rr=select(tag,mode)
            if not rr:continue
            mean=lambda key:np.mean([r[key] for r in rr])
            masks=','.join(r['shot_applied_mask'] for r in rr)
            lines.append(f"| {tag.replace('test7_','').replace('_stock','')} | {mode} | {mean('water_change_vs_off_pct'):+.2f}% | {mean('ghost_mean_pct'):.2f}% | {mean('ghost_excess_rms_pct'):.2f}% | {mean('water_snr_repeat'):.1f} | {masks} |")
    lines += ['',
        'Centered acquisitions preserve water signal to about2%, but nav0 has the lowest ghost ratio in this acquisition order. Volume phase correction increases centered ghosting (nav1 mean4.84→6.46%; nav2 5.47→6.81%); shot constant+linear also increases nav2 ghosting5.47→6.42%. Amplitude-only deramp makes little difference. These data support keeping corrections OFF for the primary analysis.','',
        '| Wide nav2 row | Slice (mm) | OFF water | Volume phase water | OFF mean ghost/water | Volume phase ghost/water | Shot linear ghost/water |','|---|---:|---:|---:|---:|---:|---:|']
    for off in select(TAGS[3]):
        matching=lambda mode:next(r for r in select(TAGS[3],mode) if r['slice']==off['slice'] and r['volume']==off['volume'])
        vol=matching('volume_deramp_phase');shot=matching('shot_linear')
        lines.append(f"| b{off['b']:g} | {off['z_mm']:+g} | {off['water']:.3f} | {vol['water']:.3f} | {off['ghost_mean_pct']:.2f}% | {vol['ghost_mean_pct']:.2f}% | {shot['ghost_mean_pct']:.2f}% |")
    lines += ['',
        'The wide challenge shows a separate phase problem: b10 offcenter ghosts are about19% while the center is3.61%. Explicit volume phase correction reduces the offcenter b10 ghosts to6.14–6.31% and raises their water signal about6%; it worsens the centered b10 ghost ratio to5.42%. Atb1000, the oil stays bright while water attenuates, so ghost/water ratios increase partly because the denominator falls. Volume phase correction helps those ratios but does not validate ADC or correct a hardware phase law. Shot correction gives no consistent image-quality benefit.','',
        'All64 mode2 imaging shots pass the constant+linear eligibility criteria (16 centered,48 wide): no rejected shots, minimum projection SNR34.25, minimum coherence0.99568; masks are11111111 for every slice-volume. Maximum fitted relative constant is10.37° and maximum absolute slope0.00198 rad/readout voxel. High navigator SNR atb1000 can be supported by the oil signal and does not establish water-specific accuracy.','']
    lines += ['',
        'Algorithms: volume correction uses the leading volume train’s L2 envelope normalized to echo1, interpolates a smooth target over |ky| for deramp, applies Wiener regularization eps0.01, and optionally conjugates the per-echo DC-sum phase. Flatten fully divides the envelope and is a noise-amplifying diagnostic. Per-shot correction fits each appended navigator’s 1D readout projection to the strongest-SNR shot using a15% peak mask; constant-only uses a weighted circular phase, and constant+linear uses weighted unwrapped least squares. It applies only with navigator SNR≥3, coherence≥0.65 and≥8 retained pixels. Rejected shots remain unchanged. Complete per-shot estimates and rejection reasons are in oct18_navigators.json. All explicit settings reproduce the public run_recon entry point to the numerical precision recorded there.','',
        'Recommendation: mode2 is operationally available for a controlled pilot, but retain nav1 with correction OFF as the conservative primary protocol until moving-subject validation supports a navigator correction setting. Differences among nav0/1/2 acquisitions can include the extra navigator excitation and acquisition order. A stationary image-quality comparison does not establish a motion benefit.','',
        '![Navigator off/on comparison](figures/physical_scanner_2026-10-18/oct18_navigators_off_on.png)','',
        '![Wide navigator challenge](figures/physical_scanner_2026-10-18/oct18_navigators_wide.png)','',
        '![Navigator diagnostics](figures/physical_scanner_2026-10-18/oct18_navigators_diagnostics.png)','']
    fragment='\n'.join(lines)
    for old,new in {
        'segment16':'segment 16','144 /16':'144 / 16','153 /17':'153 / 17',
        'leading17-view':'leading 17-view','eight17-view':'eight 17-view',
        'contributes16':'contributes 16','has128':'has 128','row0–127':'row 0–127',
        'reconstruct128':'reconstruct 128','at35':'at 35','are−2.8':'are −2.8',
        'about2%':'about 2%','mean4.84':'mean 4.84','ghosting5.47':'ghosting 5.47',
        'about19%':'about 19%','is3.61%':'is 3.61%','to6.14':'to 6.14','to5.42':'to 5.42',
        'Atb1000':'At b1000','All64':'All 64','SNR34.25':'SNR 34.25',
        'coherence0.99568':'coherence 0.99568','are11111111':'are 11111111',
        'is10.37':'is 10.37','slope0.00198':'slope 0.00198','atb1000':'at b1000',
        'echo1':'echo 1','eps0.01':'eps 0.01','a15%':'a 15%',
        'SNR≥3':'SNR ≥ 3','coherence≥0.65':'coherence ≥ 0.65','and≥8':'and ≥ 8',
    }.items(): fragment=fragment.replace(old,new)
    (OUT/'oct18_navigators.md').write_text(fragment,encoding='utf-8')


if __name__=='__main__':main()
