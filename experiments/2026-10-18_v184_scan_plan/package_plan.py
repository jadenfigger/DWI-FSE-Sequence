"""Create the selected-route ledger, recording sheet, and hash manifest."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--selected-rf',choices=['stock','newrf'],default='stock')
    ap.add_argument('--chess',choices=['rect710_mul256','gauss7ms_mul51'],default='rect710_mul256')
    ap.add_argument('--seal-validation',action='store_true')
    args=ap.parse_args()
    index=json.loads((HERE/'protocol_index.json').read_text())
    old_ledger={}
    if (HERE/'acquisition_ledger.csv').exists():
        with (HERE/'acquisition_ledger.csv').open(newline='',encoding='utf-8') as f:
            old_ledger={r['id']:r for r in csv.DictReader(f)}
    if args.seal_validation:
        final=HERE/'final_validation';final.mkdir(exist_ok=True)
        verified=[]
        for x in index['protocols']:
            src=HERE/'validation'/(x['id']+'.json')
            r=json.loads(src.read_text())
            if r.get('ppr_sha256')!=sha(ROOT/x['ppr_path']) or r.get('status') not in ('MODEL_PASS','CONTROL_FLOW_PASS_PLAYBACK_WARNINGS'):
                raise RuntimeError('Cannot seal stale/rejected validation: '+x['id'])
            if r.get('source_sha256')!=sha(ROOT/r['source']):
                raise RuntimeError('Source bytes changed: '+x['id'])
            expected='scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84'+('_newrf' if x['source_variant']=='newrf' else '')+'.ppl'
            if r['source']!=expected:
                raise RuntimeError('Wrong RF source branch: '+x['id'])
            if x['source_variant']=='newrf' and not {'pf18','pf19'}.issubset(r['inputs']['libraries']):
                raise RuntimeError('Missing paired RF libraries: '+x['id'])
            shutil.copyfile(src,final/src.name)
            verified.append({'id':r['id'],'ppr_sha256':r['ppr_sha256'],'status':r['status']})
        old=json.loads((HERE/'validation/summary.json').read_text())
        old['protocols']=verified
        old['status_counts']={s:sum(r['status']==s for r in verified) for s in sorted({r['status'] for r in verified})}
        old['all_exact_ppr_and_source_hashes_match']=True
        (final/'summary.json').write_text(json.dumps(old,indent=2)+'\n')
    validation_folder='final_validation' if (HERE/'final_validation/summary.json').exists() else 'validation'
    rows=[];manifest=[]
    for x in index['protocols']:
        p=ROOT/x['ppr_path']; vp=HERE/validation_folder/(x['id']+'.json')
        v=json.loads(vp.read_text()) if vp.exists() else {}
        exact=v.get('ppr_sha256')==sha(p)
        manifest.append({'id':x['id'],'ppr':p.relative_to(HERE).as_posix(),'sha256':sha(p),
                         'source':v.get('source'),'source_sha256':v.get('source_sha256'),
                         'libraries':v.get('inputs',{}).get('libraries',{}),
                         'includes':v.get('inputs',{}).get('includes',{}),
                         'validation':vp.relative_to(HERE).as_posix(),
                         'validation_hash_matches_ppr':exact,
                         'status':v.get('status','NOT_RUN') if exact else 'STALE_OR_MISSING',
                         'errors':v.get('errors',[]),'vendor_compile':'NOT_PERFORMED',
                         'console_acceptance':'NOT_PERFORMED','physical_measurement':'NOT_PERFORMED'})
        rf_screen=x['id'].startswith(('02_','03_'))
        chosen_on=x['id']==f"T10_ADC_{args.chess}_{args.selected_rf}"
        core=rf_screen or (x['source_variant']==args.selected_rf and
             (not x['optional'] or chosen_on) and not x['id'].startswith('T5_single_'))
        if not core: continue
        shots=x['pe']//x['etl']+(x['nav']>0)
        best=(x['volumes']*shots+4)*x['tr_ms']/1000
        conservative=x['volumes']*(shots+4)*x['tr_ms']/1000
        rows.append({'id':x['id'],'test':x['id'].split('_')[0],
            'ppr':x['ppr_path'],'table_rows':len(x['rows']),'volumes':x['volumes'],
            'slices':len(x['slices']),'tr_ms':x['tr_ms'],'dummy_cycles_at_start':4,
            'source_flow_seconds':best,'conservative_seconds':conservative,
            'model_elapsed_seconds':v.get('executed_model_seconds','') if exact else '',
            'actual_seconds':'','status':'NOT_ACQUIRED','reason_or_notes':''})
    # Order by test number, preserving paired source baseline-first order.
    def key(r):
        s=r['id']; return int(s[1:].split('_')[0]) if s.startswith('T') else int(s.split('_')[0])
    rows.sort(key=key)
    for id_,test_,cost in [('SETUP_SCOUT_SPECTRUM_RF_CAL','1',300),
                           ('CHESS_INDEPENDENT_CALIBRATIONS','6',120),
                           ('SOURCE_INITIALIZATION_ALLOWANCE','0',10)]:
        rows.append({'id':id_,'test':test_,'ppr':'Installed vendor workflow; exact protocols not supplied' if cost!=10 else '',
            'table_rows':'record actual','volumes':'record actual','slices':'record actual',
            'tr_ms':'record actual','dummy_cycles_at_start':'record actual',
            'source_flow_seconds':cost,'conservative_seconds':cost,'model_elapsed_seconds':'',
            'actual_seconds':'','status':'ALLOWANCE_NOT_MEASURED','reason_or_notes':'Acquisition time only; never count manual work here'})
    rows.sort(key=lambda r:int(r['test'].lstrip('T')))
    best=sum(r['source_flow_seconds'] for r in rows)
    worst=sum(r['conservative_seconds'] for r in rows)
    cumulative_best=cumulative_worst=0
    for r in rows:
        cumulative_best+=r['source_flow_seconds'];cumulative_worst+=r['conservative_seconds']
        r['cumulative_source_flow_seconds']=round(cumulative_best,3)
        r['cumulative_conservative_seconds']=round(cumulative_worst,3)
        previous=old_ledger.get(r['id'],{})
        for field in ('actual_seconds','status','reason_or_notes'):
            if previous.get(field): r[field]=previous[field]
    with (HERE/'acquisition_ledger.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    fields=['record_id','test','source_ppr_hash','purpose','acquisition_or_manual',
            'start_time','end_time','elapsed_seconds','cumulative_acquisition_seconds',
            'actual_volumes_rows_slices','temperature_C_method','water_frequency_linewidth_Hz',
            'oil_water_offsets_Hz','TX_RFcal_p180_RX','TE_ESP_TR_geometry_changes',
            'abort_error_row_shot_PE','decision_fallback_notes','raw_data_path']
    if not (HERE/'session_record.csv').exists():
        with (HERE/'session_record.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for r in rows: w.writerow({'record_id':r['id'],'test':r['test'],'purpose':r['id'],
                                      'acquisition_or_manual':'acquisition'})
            w.writerow({'record_id':'CONTINGENCY_ADDITIONAL_ACQUISITIONS','purpose':'Append one row per failed/repeated/optional/calibration acquisition','acquisition_or_manual':'acquisition'})
            w.writerow({'record_id':'MANUAL_WORK','purpose':'Append placement/loading/adjustment/analysis periods separately','acquisition_or_manual':'manual'})
    summary={'selected_rf_branch':args.selected_rf,'selected_chess_branch':args.chess,
             'selection_is_provisional_not_measured':True,'core_ppr_count':len(rows)-3,
             'core_seconds_source_flow_with_allowances':best,
             'core_seconds_conservative_with_allowances':worst,
             'contingency_acquisition_cap_seconds':600,'hard_ceiling_seconds':4500,
             'conservative_plus_full_contingency_seconds':worst+600,
             'calibration_vendor_protocols_not_defined':True}
    (HERE/'budget.json').write_text(json.dumps(summary,indent=2)+'\n')
    assert worst+600<=4500
    inputs=json.loads((HERE/validation_folder/'summary.json').read_text()).get('frozen_inputs',[]) if (HERE/validation_folder/'summary.json').exists() else []
    out={'status':'PREPARED; vendor/console/calibration/playback-warning gates pending',
         'budget':summary,'protocols':manifest,'frozen_inputs':inputs,
         'preparation_files':{p.name:sha(p) for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.md','.csv')},
         'model_engine_sha256':{f:sha(ROOT/f) for f in ('dwfse/ppl/run.py','dwfse/ppl/interp.py',
             'dwfse/ppl/ppr.py','dwfse/ppl/events.py','scanner/recon/bare_bones_recon_fse.py',
             'scanner/recon/effective_b.py','scanner/recon/shot_navigator.py')},
         'frozen_sequence_implementation_changed':False}
    (HERE/'manifest.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    print('Validation:',{s:sum(x['status']==s for x in manifest) for s in sorted({x['status'] for x in manifest})})

if __name__=='__main__':main()
