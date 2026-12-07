"""T6/T10 read-only CHESS and b0-reference analysis; run from any directory.

Output only docs/data and docs/figures/physical_scanner_2026-10-18.
No corrected images, raw data or sequence files are written.
"""
from pathlib import Path
import csv
import json
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oct18_common as c

OUT = Path(__file__).resolve().parent
FIG = c.FIG
T6 = {
    'rect': 'test6_CHESS_rect710_mul256_stock',
    'off': 'test6_CHESS_off_stock',
    'off_extra': 'test6_CHESS_off_extra_stock',
    'gauss': 'test6_CHESS_gauss7ms_mul51_stock',
}
T10 = {'off': 'test10_ADC_off_stock', 'rect': 'test10_ADC_rect710_mul256_stock'}


def clean(x):
    if isinstance(x, dict): return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [clean(v) for v in x]
    if isinstance(x, np.ndarray): return clean(x.tolist())
    if isinstance(x, np.generic): return x.item()
    return x


def writecsv(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, keys)
        w.writeheader(); w.writerows(rows)


def signal_fit(b, s, mode, sigma):
    """Constant-variance signal least squares. b10 mode anchors measured b10.

    free_shells uses four +z shells (100..1000) and a free intercept;
    b10_to_shells uses b10+x plus four +z shells, a mixed-direction operational fit.
    Uncertainties are fit residual diagnostics, not repeated-acquisition confidence.
    """
    b, s, sigma = np.asarray(b), np.asarray(s), np.asarray(sigma)
    if mode in ('b10_to_shells','b0_to_shells'):
        ids = np.arange(1, 6) if mode=='b10_to_shells' else np.array([0,2,3,4,5])
        b_, s_, sig_ = b[ids], s[ids], sigma[ids]
        ref = float(s_[0]); bref = float(b_[0])
        opt = least_squares(lambda p: (ref*np.exp(-p[0]*(b_[1:]-bref))-s_[1:])/sig_[1:], [.002], bounds=(0,.02))
        D = float(opt.x[0]); S0 = float(ref*np.exp(D*bref)); pred = ref*np.exp(-D*(b_-bref)); dof = 3
    else:
        ids = np.arange(2, 6)
        b_, s_, sig_ = b[ids], s[ids], sigma[ids]
        opt = least_squares(lambda p: (p[0]*np.exp(-p[1]*b_)-s_)/sig_, [float(s[1]), .002], bounds=([0,0],[np.inf,.02]))
        S0, D = map(float,opt.x); pred = S0*np.exp(-D*b_); dof = 2
    res = s_-pred
    logres = np.log(s_)-np.log(pred)
    return dict(adc_mm2_s=D, s0=S0, ids=ids, prediction=pred, signal_residual=res,
                max_abs_residual_pct=float(100*np.max(abs(res/s_))),
                rms_log_residual=float(np.sqrt(np.mean(logres**2))),
                chi2_reduced_thermal_only=float(np.sum((res/sig_)**2)/dof),
                caveat='Residual/thermal-noise diagnostics; systematic ghosts, reference drift and CHESS history are not in the uncertainty model.')


def run():
    FIG.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, tag in list(T6.items())+list(T10.items()):
        p = c.protocol(tag)
        for v in range(p['volumes']):
            for sl,z in enumerate(p['slice_offsets_mm']):
                r = c.scan_metrics(tag, v, sl)
                r.update(group=c.SCANS[tag]['group'], setup=label,z_mm=z,b_requested=p['b_per_volume'][v])
                rows.append(r)
    t6 = {}
    base = [r for r in rows if r['tag'] in (T6['off'],T6['off_extra'])]
    for label, tag in T6.items():
        rr = [r for r in rows if r['tag']==tag]
        t6[label] = dict(tag=tag, time_min=c.SCANS[tag]['minutes_from_first'],
                        protocol_chess=c.protocol(tag)['chess'],
                        water_mean=np.mean([r['water'] for r in rr]),oil_mean=np.mean([r['oil'] for r in rr]),
                        water_cv_pct=[100*r['water_cv'] for r in rr],ghost_pct=[100*r['ghost'] for r in rr],
                        repeat_water_range_pct=100*np.ptp([r['water'] for r in rr])/np.mean([r['water'] for r in rr]),
                        repeat_oil_range_pct=100*np.ptp([r['oil'] for r in rr])/np.mean([r['oil'] for r in rr]))
        if label in ('rect','gauss'):
            bwater=np.array([r['water'] for r in base]); boil=np.array([r['oil'] for r in base])
            onwater=np.array([r['water'] for r in rr]); onoil=np.array([r['oil'] for r in rr])
            retention=onwater[:,None]/bwater
            suppression=1-onoil[:,None]/boil
            t6[label].update(water_retention_pct=100*np.mean(onwater)/np.mean(bwater),
                             oil_suppression_pct=100*(1-np.mean(onoil)/np.mean(boil)),
                             water_retention_repeat_drift_range_pct=100*np.array([retention.min(),retention.max()]),
                             oil_suppression_repeat_drift_range_pct=100*np.array([suppression.min(),suppression.max()]),
                             pass_60pct_oil_5pct_water=bool(suppression.min()>=.60 and retention.min()>=.95))
            # Sector response distinguishes gross B1/water nonuniformity from scalar drift.
            ms=c.masks(tag); Y,X=np.indices(ms.water.shape);g=ms.geom
            q=(Y>=ms.water.shape[0]/2+g['cy']/35*128).astype(int)*2+(X>=64+g['cx']/35*128)
            on=c.images(tag).mean(axis=(0,1)); off=np.mean([c.images(T6[k]).mean(axis=(0,1)) for k in ('off','off_extra')],axis=0)
            t6[label]['water_quadrant_retention_pct']=[100*np.mean(on[ms.water&(q==i)])/np.mean(off[ms.water&(q==i)]) for i in range(4)]
    # ON acquisitions are outside, not between, the two OFF times.
    t6['interpretation'] = ('Rect precedes both OFF references; Gaussian follows both. OFF/OFF_extra provide a repeat/drift sensitivity range, not a true temporal interpolation bracket. Two repeats cannot establish a population confidence interval.')

    # T10 attenuation, raw navigator and imaging-line anomaly, all slices.
    t10 = {}; echo_rows = []; fit_rows = []; eff_ready=hasattr(c,'effective_b')
    for label,tag in T10.items():
        p=c.protocol(tag); ims=c.images(tag); b=np.asarray(p['b_per_volume'])
        if eff_ready:
            bm=c.effective_b(tag,strict=True);be=np.asarray(bm['EffectiveBValue'],float)
        else: be=None;bm=None
        t10[label] = dict(tag=tag,slices=[],b_requested=b,b_effective=be,effective_b_metadata=bm)
        for sl,z in enumerate(p['slice_offsets_mm']):
            rr=[r for r in rows if r['tag']==tag and r['slice']==sl]
            s=np.array([r['water'] for r in rr]);oil=np.array([r['oil'] for r in rr]); ms=c.masks(tag,sl)
            sig=np.array([r['sigma_mask'] for r in rr])/np.sqrt(ms.water.sum())
            nav=np.array([c.echo_envelope(tag,v,sl) for v in range(6)])
            navrat=nav[0]/nav[1]
            # Water-only 1-D readout wings exclude both the physical inner tube
            # and the chemically shifted oil footprint, with the common erosion.
            g=ms.geom;x=(np.arange(p['no_samples'])-p['no_samples']/2)*p['fov_mm']/p['no_samples'];margin=c.MARGIN_PX*c.PX_MM
            wings=((x<min(g['hx']-g['Rh'],g['ox']-g['ro'])-margin)|(x>max(g['hx']+g['Rh'],g['ox']+g['ro'])+margin))&(abs(x-g['cx'])<g['R']-margin)
            navproj=np.array([abs(np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(c.volume_nav(tag,v,sl),axes=1),axis=1),axes=1)) for v in range(6)])
            navwater=navproj[:,:,wings].mean(axis=2)
            waternavrat=navwater[0]/navwater[1]
            waternavlate=float(np.median(waternavrat[1:8]))
            navwatersignal=navwater[:,1:8].mean(axis=1)
            # Echoes2..8 avoid the noisy late off-center echo trains in the primary anomaly diagnostic.
            late=float(np.median(navrat[1:8]))
            line=np.array([np.linalg.norm(c.split(tag,v,sl)['img_lines'],axis=1).reshape(-1,p['etl']) for v in range(2)])
            linerat=line[0]/line[1]
            for e in range(p['etl']):
                echo_rows.append(dict(tag=tag,slice=sl,z_mm=z,echo=e+1,nav_b0_div_b10=navrat[e],nav_water_wings_b0_div_b10=waternavrat[e],
                                      imaging_b0_div_b10_shot0=linerat[0,e],imaging_b0_div_b10_shot1=linerat[1,e],
                                      imaging_b0_div_b10_shot2=linerat[2,e],imaging_b0_div_b10_shot3=linerat[3,e]))
            rs=dict(slice=sl,z_mm=z,water=s,oil=oil,noise_mask_sigma=[r['sigma_mask'] for r in rr],
                    water_snr=[r['water']/r['sigma_mask'] for r in rr],oil_snr=[r['oil']/r['sigma_mask'] for r in rr],
                    water_cv_pct=[100*r['water_cv'] for r in rr],ghost_pct=[100*r['ghost'] for r in rr],
                    b0_b10_water_ratio=s[0]/s[1],nav_b0_b10_per_echo=navrat,
                    nav_water_wing_columns=np.flatnonzero(wings),nav_water_wings_b0_b10_per_echo=waternavrat,
                    nav_water_wings_mean_echo2_8=navwatersignal,
                    nav_water_echo1_deficit_vs_echo2_8_pct=100*(1-waternavrat[0]/waternavlate),
                    image_b0_deficit_vs_water_nav_echo2_8_pct=100*(1-(s[0]/s[1])/waternavlate),
                    nav_echo1_deficit_vs_echo2_8_pct=100*(1-navrat[0]/late),
                    image_b0_deficit_vs_nav_echo2_8_pct=100*(1-(s[0]/s[1])/late),
                    imaging_echo1_b0_b10_each_shot=linerat[:,0],
                    imaging_echo2_8_b0_b10_median_each_shot=np.median(linerat[:,1:8],axis=1),
                    fits={},nav_water_fits={})
            for bname,bvals in [('requested',b)]+([('effective',be)] if be is not None else []):
                rs['fits'][bname]={};rs['nav_water_fits'][bname]={}
                for mode in ('b10_to_shells','free_shells','b0_to_shells'):
                    f=signal_fit(bvals,s,mode,sig);rs['fits'][bname][mode]=f
                    nf=signal_fit(bvals,navwatersignal,mode,np.ones(6));rs['nav_water_fits'][bname][mode]=nf
                    fit_rows.append(dict(tag=tag,slice=sl,z_mm=z,b_basis=bname,mode=mode,**{k:v for k,v in f.items() if np.isscalar(v)}))
            # Per-shell b10-derived ADC is operational and mixes x reference with z shells.
            rs['adc_each_shell_requested_mm2_s']=-np.log(s[2:]/s[1])/(b[2:]-b[1])
            t10[label]['slices'].append(rs)
    comparisons=[]
    for sl,z in enumerate(c.protocol(T10['off'])['slice_offsets_mm']):
        a=t10['off']['slices'][sl];d=t10['rect']['slices'][sl]
        row=dict(slice=sl,z_mm=z,water_on_off_pct=100*d['water']/a['water'],oil_suppression_pct=100*(1-d['oil']/a['oil']),
                 nav_water_wings_on_off_pct=100*d['nav_water_wings_mean_echo2_8']/a['nav_water_wings_mean_echo2_8'],
                 interpretation='Outer slices have severe ghosts; ADCs are sensitivity diagnostics, not valid independent water diffusion standards.' if sl!=1 else 'Central slice is the best quantitative slice; one sequential OFF/ON PPR each, with no settled repeat.')
        for basis in a['fits']:
            for mode in a['fits'][basis]:
                row[f'adc_on_off_{basis}_{mode}_pct']=100*(d['fits'][basis][mode]['adc_mm2_s']/a['fits'][basis][mode]['adc_mm2_s']-1)
                row[f'nav_water_adc_on_off_{basis}_{mode}_pct']=100*(d['nav_water_fits'][basis][mode]['adc_mm2_s']/a['nav_water_fits'][basis][mode]['adc_mm2_s']-1)
        comparisons.append(row)

    result=dict(t6=t6,t10=t10,t10_on_off_comparison=comparisons,
                effective_b_available=eff_ready,
                methods=dict(reconstruction='Plain centric-reordered FFT magnitude; navigator and shot corrections off.',
                             masks='Shared fixed physical masks from T6 OFF centered reference: water eroded annulus excluding glass and shifted oil footprint; oil eroded core.',
                             noise='Fixed corner noise mask Rayleigh sigma; corner-square estimate also retained in CSV because ghost leakage can inflate it.',
                             fit='Signal-domain nonlinear least squares with thermal-noise mean-ROI weights. b10+x anchor with +z shells, and +z-only free-intercept b100..1000; b0 excluded.',
                             uncertainty='T6 repeat/drift envelope is descriptive. T10 has no within-row repeat, no measured temperature and no settled b1000 control. Fit residuals do not measure acquisition repeatability.',
                             b0_anomaly='Compare b0/b10 raw navigator echo1 against median echoes2..8, both total L2 and water-only readout wings; inspect matched-ky imaging echo1 ratios by shot. Full-train ratios saved. No dummy cycles at row changes.',
                             oil_adc='No oil ADC fit: T6/T10 assess suppression only. Any noise-floor residual is unfit for oil ADC; present residual includes coherent oil and ghost contamination.'))
    (OUT/'oct18_chess.json').write_text(json.dumps(clean(result),indent=2),encoding='utf-8')
    writecsv('oct18_chess.csv',rows);writecsv('oct18_chess_echoes.csv',echo_rows);writecsv('oct18_chess_adc.csv',fit_rows)
    makefig(result)
    makemd(result)
    print(json.dumps(clean(dict(t6=t6,t10_on_off_comparison=comparisons,effective_b_available=eff_ready)),indent=2))


def makefig(r):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    f,axs=plt.subplots(2,4,figsize=(15,7.5),layout='constrained')
    for ax,(label,tag) in zip(axs[0],T6.items()):
        im=c.images(tag).mean(axis=(0,1));ax.imshow(im,cmap='gray',vmin=0,vmax=1.35,origin='lower')
        ax.set_title(f'{label}: mean of two repeats');ax.set_xticks([]);ax.set_yticks([])
        ms=c.masks(tag);ax.contour(ms.water,levels=[.5],colors=['cyan'],linewidths=.5);ax.contour(ms.oil,levels=[.5],colors=['orange'],linewidths=.5)
    ax=axs[1,0]; labs=['rect','gauss']; xx=np.arange(2)
    for i,l in enumerate(labs):
        d=r['t6'][l];mu=d['oil_suppression_pct'];lo,hi=d['oil_suppression_repeat_drift_range_pct']
        ax.errorbar(i,mu,yerr=[[mu-lo],[hi-mu]],fmt='o',capsize=5)
    ax.axhline(60,color='gray',ls='--');ax.set_xticks(xx,labs);ax.set_ylim(0,100);ax.set_ylabel('Oil suppression (%)');ax.set_title('All ON/OFF repeat pairings')
    ax=axs[1,1]
    for i,l in enumerate(labs):
        d=r['t6'][l];mu=d['water_retention_pct'];lo,hi=d['water_retention_repeat_drift_range_pct']
        ax.errorbar(i,mu,yerr=[[mu-lo],[hi-mu]],fmt='o',capsize=5)
    ax.axhline(95,color='gray',ls='--');ax.set_xticks(xx,labs);ax.set_ylim(90,103);ax.set_ylabel('Water retention (%)')
    for ax,key,title in [(axs[1,2],'water_cv_pct','Water spatial CV (%)'),(axs[1,3],'ghost_pct','Ghost / water (%)')]:
        for i,l in enumerate(T6):ax.plot([i,i],r['t6'][l][key],marker='o')
        ax.set_xticks(np.arange(4),list(T6),rotation=20);ax.set_title(title)
    f.suptitle('T6: rectangular CHESS meets the phantom screen; Gaussian seed under-suppresses\nFixed water/oil ROIs; errors are descriptive repeat/drift ranges, not confidence intervals',fontsize=14)
    f.savefig(FIG/'oct18_chess_screen.png',dpi=170);plt.close(f)

    f,axs=plt.subplots(2,3,figsize=(15,8),layout='constrained')
    for sl,z in enumerate([-2.8,0,2.8]):
        ax=axs[0,sl]
        for label,col in [('off','C0'),('rect','C1')]:
            d=r['t10'][label]['slices'][sl];b=np.array(r['t10'][label]['b_requested']);s=np.array(d['water']);
            ax.semilogy(b,s/s[1],marker='o',color=col,label=label)
            fit=d['fits']['requested']['b10_to_shells'];bb=np.linspace(10,1000,100);ax.plot(bb,np.exp(-fit['adc_mm2_s']*(bb-10)),color=col,ls='--')
        ax.set_title(f'z={z:+.1f} mm'+(' — severe ghosts' if sl!=1 else ' — center'));ax.set_xlabel('Requested b (s/mm²)');ax.set_ylabel('Water / b10 water');ax.legend()
        ax=axs[1,sl]
        for label,col in [('off','C0'),('rect','C1')]:
            d=r['t10'][label]['slices'][sl];rat=np.asarray(d['nav_b0_b10_per_echo']);rat=rat/np.median(rat[1:8]);ax.plot(np.arange(1,17),rat,ls=':',alpha=.7,label=label+' total L2',color=col)
            rat=np.asarray(d['nav_water_wings_b0_b10_per_echo']);rat=rat/np.median(rat[1:8]);ax.plot(np.arange(1,17),rat,marker='.',label=label+' water wings',color=col)
        ax.axhline(1,color='gray',ls=':');ax.set_xlabel('Navigator echo');ax.set_ylabel('b0 / b10 relative to echoes 2–8');ax.legend()
    f.suptitle('T10: inspect center ADC separately from outer-slice ghosts\nb0 has echo-1 and image bias; b10 remains the reference. Lines use requested b.',fontsize=14)
    f.savefig(FIG/'oct18_chess_adc_b0.png',dpi=170);plt.close(f)

    f,axs=plt.subplots(2,6,figsize=(17,6),layout='constrained')
    for row,label in enumerate(('off','rect')):
        ims=c.images(T10[label]);
        for i,v in enumerate((0,1)):
            for sl,z in enumerate([-2.8,0,2.8]):
                ax=axs[row,3*i+sl];ax.imshow(ims[v,sl],cmap='gray',vmin=0,vmax=2.7,origin='lower',extent=(-17.5,17.5,-17.5,17.5));ax.set_xticks([]);ax.set_yticks([]);ax.set_title(f'{label}, b{v*10}, z{z:+.1f}')
    f.suptitle('T10 b0/b10 images: common absolute scale within PE64; outer-slice ghosts remain with CHESS',fontsize=14)
    f.savefig(FIG/'oct18_chess_t10_images.png',dpi=170);plt.close(f)


def makemd(r):
    t6=r['t6'];off=r['t10']['off']['slices'][1];on=r['t10']['rect']['slices'][1]
    lines=['# T6/T10 CHESS and b0-reference analysis','',
           '## T6 — purpose, result and decision','',
           'Purpose: independently screen rectangular 710 µs/mul256 and Gaussian 7 ms/mul51 CHESS for at least 60% oil reduction while retaining at least 95% of water signal, without worse spatial uniformity or ghosts. Both shapes used the recorded −1400 Hz carrier. No measured carrier/shape calibration or decision note was saved.','',
           '| Setup | Oil suppression | Water retained | Oil repeat/drift envelope | Water repeat/drift envelope | Decision |',
           '|---|---:|---:|---:|---:|---|']
    for lab in ('rect','gauss'):
        d=t6[lab];ol,oh=d['oil_suppression_repeat_drift_range_pct'];wl,wh=d['water_retention_repeat_drift_range_pct']
        lines.append(f"| {lab} | {d['oil_suppression_pct']:.2f}% | {d['water_retention_pct']:.2f}% | {ol:.2f}–{oh:.2f}% | {wl:.2f}–{wh:.2f}% | {'PASS' if d['pass_60pct_oil_5pct_water'] else 'FAIL: oil suppression'} |")
    lines += ['',t6['interpretation'],'',
              'The ranges include all two-ON by four-OFF repeat pairings, so they explicitly include both repeat variation and the OFF-reference difference. They are not 95% confidence intervals. Rectangular CHESS passes even the worst observed pairing. Gaussian fails even the best pairing.','',
              '| Setup | Water CV, both repeats | Ghost / water, both repeats |', '|---|---:|---:|']
    for lab in T6:
        d=t6[lab];lines.append(f"| {lab} | {d['water_cv_pct'][0]:.2f}, {d['water_cv_pct'][1]:.2f}% | {d['ghost_pct'][0]:.2f}, {d['ghost_pct'][1]:.2f}% |")
    lines += ['',f"Rectangular water retention by four annulus quadrants: {', '.join(f'{v:.2f}%' for v in t6['rect']['water_quadrant_retention_pct'])}. No gross water-selectivity penalty or new center-slice ghost problem appears. Residual oil remains coherent and far above thermal noise; suppression is incomplete.",'',
              '## T10 — purpose, result and decision','',
              'Purpose: test the b0 first-echo anomaly and compare the same b0+x, b10+x, b100/300/600/1000+z sequence with rectangular CHESS OFF/ON. Gaussian T10 and the optional settled high-b control were not acquired. There is one acquisition per row; four dummy cycles occur once at PPR start, not at row transitions.','',
              '| Slice | b10 ON/OFF water | b1000 ON/OFF water | b10 oil reduction | b1000 oil reduction |', '|---|---:|---:|---:|---:|']
    for d in r['t10_on_off_comparison']:
        lines.append(f"| {d['z_mm']:+.1f} mm | {d['water_on_off_pct'][1]:.2f}% | {d['water_on_off_pct'][5]:.2f}% | {d['oil_suppression_pct'][1]:.2f}% | {d['oil_suppression_pct'][5]:.2f}% |")
    lines += ['',
              'Outer-slice water ghost ratios are approximately 46–59% at b10 and spatial CV is 42–47%; the center is approximately 5–6% ghost/water with 5–6% CV. Outer-slice ADC estimates are retained as distortion-sensitive diagnostics and cannot establish water diffusion accuracy. CHESS does not repair the outer-slice phase/ghost problem.','',
              '### Center-slice ADC','',
              'Fitting is in signal space with constant thermal-noise mean-ROI variance weights. The b10 anchor is +x while the four shells are +z, so the anchored result is an operational mixed-direction ADC. The free-intercept b100–1000 fit isolates +z shells; b0 is excluded from both. Fit residuals and thermal-noise weights understate systematic uncertainty when ghosts, history or drift vary between rows.','',
              '| b basis / fit | OFF ADC ×10⁻³ mm²/s | Rect ADC ×10⁻³ mm²/s | ON change |', '|---|---:|---:|---:|']
    for basis in off['fits']:
        for mode in ('b10_to_shells','free_shells'):
            a=off['fits'][basis][mode]['adc_mm2_s'];b=on['fits'][basis][mode]['adc_mm2_s']
            lines.append(f'| {basis} / {mode} | {a*1000:.4f} | {b*1000:.4f} | {100*(b/a-1):+.2f}% |')
    lines += ['',
              'This sequential OFF/ON image difference cannot be assigned uniquely to direct CHESS water loss: there is no within-row repeat or time-matched second OFF PPR, and ghosts contaminate the OFF high-b water ROI. T6 alone supports water retention at b10; it does not establish ADC equivalence under CHESS. Keep the primary phantom ADC benchmark CHESS OFF for comparability with T9. For the rat pilot, rectangular CHESS ON is the tested candidate if a same-coil in-vivo ON/OFF check confirms water retention and improved fat ghosts; use the same chosen CHESS state for every row of the diffusion table. No oil ADC is inferred from suppressed-oil measurements or ghost-contaminated core signals.','',
              f"The raw navigator provides a useful independent diagnostic: restrict readout projections to water-only wings outside both the physical inner tube and chemically shifted oil footprint, then average echoes 2–8. Center ON/OFF water retention is {r['t10_on_off_comparison'][1]['nav_water_wings_on_off_pct'][1]:.2f}% at b10 and {r['t10_on_off_comparison'][1]['nav_water_wings_on_off_pct'][5]:.2f}% at b1000, versus 97.43% and 86.19% in images. This supports image reconstruction/ghost contamination as a substantial contributor to the apparent high-b ON/OFF difference. It does not prove all remaining differences are artifactual.",'',
              '| Water-wing navigator fit | OFF ADC ×10⁻³ mm²/s | Rect ADC ×10⁻³ mm²/s | ON change |','|---|---:|---:|---:|']
    for basis in off['nav_water_fits']:
        for mode in ('b10_to_shells','free_shells'):
            a=off['nav_water_fits'][basis][mode]['adc_mm2_s'];b=on['nav_water_fits'][basis][mode]['adc_mm2_s']
            lines.append(f'| {basis} / {mode} | {a*1000:.4f} | {b*1000:.4f} | {100*(b/a-1):+.2f}% |')
    lines += ['',
              '### b0 anomaly and settling','',
              f"Center total raw navigator L2 echo 1 is {off['nav_echo1_deficit_vs_echo2_8_pct']:.2f}% weaker OFF and {on['nav_echo1_deficit_vs_echo2_8_pct']:.2f}% weaker ON relative to the b0/b10 ratio in echoes 2–8. This mixes oil and water. The water-only projection wings show only {off['nav_water_echo1_deficit_vs_echo2_8_pct']:.2f}% and {on['nav_water_echo1_deficit_vs_echo2_8_pct']:.2f}% corresponding deficits. The b0 image water is {off['image_b0_deficit_vs_water_nav_echo2_8_pct']:.2f}% OFF and {on['image_b0_deficit_vs_water_nav_echo2_8_pct']:.2f}% ON below the water-only raw-echo ratio. The image-reference issue remains, but the older whole-water raw echo-1 deficit is not reproduced at its former 4–5% magnitude. No independent b0 repeat isolates a pure b0 pathway effect from history.",'',
              f"Reference sensitivity: anchoring the same +z shell fit to b0 rather than b10 changes the effective-b image ADC by {100*(off['fits']['effective']['b0_to_shells']['adc_mm2_s']/off['fits']['effective']['b10_to_shells']['adc_mm2_s']-1):+.2f}% OFF and {100*(on['fits']['effective']['b0_to_shells']['adc_mm2_s']/on['fits']['effective']['b10_to_shells']['adc_mm2_s']-1):+.2f}% ON. This is a diagnostic sensitivity calculation, not the primary ADC estimator.",'',
              '| Setup | Center imaging echo1 b0/b10, shot 1/2/3/4 | Median echoes2–8 b0/b10, same shots |','|---|---|---|']
    for lab,d in [('off',off),('rect',on)]:
        lines.append(f"| {lab} | {', '.join(f'{v:.3f}' for v in d['imaging_echo1_b0_b10_each_shot'])} | {', '.join(f'{v:.3f}' for v in d['imaging_echo2_8_b0_b10_median_each_shot'])} |")
    lines += ['',
              'Matched-ky imaging-line norms compare the same sampling positions between b0 and b10. Their echo1 deficits do not disappear monotonically after the first imaging shot (notably in CHESS ON), so they do not support a simple one-shot settling correction. The volume navigator occurs first; four imaging excitations follow at different ky. These data cannot prove steady state at every row, or distinguish every coherent pathway from state history. Preserve b10 as the reference and consider a repeated b10/b0/b10 diagnostic only if time permits.','',
              '## Reproducibility and limits','',
              'Run `python docs/data/oct18_chess.py`. Full per-volume/per-slice image metrics, raw echo ratios, fit diagnostics and all three-slice results are in the matching CSV/JSON. The code writes only derived analysis/figures. It does not alter raw scans, frozen sequences or the existing reconstruction implementation.','',
              'Figures: `oct18_chess_screen.png`, `oct18_chess_adc_b0.png`, and `oct18_chess_t10_images.png`. Magnitude images use the validated shared loader and fixed phantom geometry. Absolute magnitudes must not be compared across PE128 T6 and PE64 T10 without accounting for FFT scaling.']
    if not r['effective_b_available']: lines += ['', '**Effective-b recomputation pending:** current fit table uses requested b only; rerun after the validated effective-b helper is available.']
    (OUT/'oct18_chess.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__': run()
