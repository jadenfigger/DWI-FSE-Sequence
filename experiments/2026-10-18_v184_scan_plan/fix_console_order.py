"""Fix PPR editable-variable order and package prior-day folder conventions."""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE.with_name('2026-10-18_v184_scan_plan_console_fixed')
sys.path.insert(0,str(ROOT))
from dwfse.ppl.ppr import read_ppr

def ordered_bytes(data,source):
    """Rebuild the entire main PARAMLIST block, including array positions.

    Geometry/header records retain their accepted layout. Main controls from
    FOVf through the final gating control form one block before DSP_ROUTINE.
    Sorting scalar slots alone is insufficient: arrays must move with them.
    """
    param=source.read_text(encoding='latin1').split('/* PARAMLIST',1)[1].split('*/',1)[0]
    decl=[]
    for line in param.splitlines():
        if re.match(r'^(?:EDITTEXT|SCROLLBAR)\b',line):
            decl.append(('VAR',line.split(',')[-1].strip(' ;\r').lower()))
        elif re.match(r'^VAR_ARRAY\b',line):
            fields=next(csv.reader([line.split(None,1)[1]],skipinitialspace=True))
            decl.append(('VAR_ARRAY',fields[6].strip().lower()))
    assert len(decl)==len(set(decl)), 'Duplicate editable declaration'
    normalized=data.decode('latin1').replace('\r\n','\n')
    blocks=[b for b in re.split(r'(?m)(?=^:)',normalized) if b]
    records={}
    def key(block):
        m=re.match(r'^:(VAR|VAR_ARRAY)\s+(\w+),',block)
        return (m[1],m[2].lower()) if m else None
    for block in blocks:
        k=key(block)
        if k in decl:
            assert k not in records,k
            records[k]=block
    assert set(records)==set(decl),str(set(decl)-set(records))
    split=decl.index(('VAR','fovf'))
    main=decl[split:];mainkeys=set(main)
    result=[];inserted=False
    for block in blocks:
        k=key(block)
        if k in mainkeys:
            if not inserted:
                result.extend(records[k].rstrip('\n')+'\n' for k in main)
                inserted=True
        else: result.append(block.rstrip('\n')+'\n')
    actual=[key(b) for b in result if key(b) in decl]
    assert actual==decl,'Combined scalar/array order differs from PARAMLIST'
    # No controls may trail DSP/data/header records.
    tail=''.join(result).split(':DSP_ROUTINE',1)[1]
    assert not re.search(r'^:(?:VAR|VAR_ARRAY)\s',tail,re.M)
    return ''.join(result).replace('\n','\r\n').encode('latin1')

def main():
    OUT.mkdir(exist_ok=True)
    index=json.loads((HERE/'protocol_index.json').read_text())
    manifest=[]
    for item in index['protocols']:
        original=ROOT/item['ppr_path']
        source=ROOT/'scanner'/('FSE_dwi_CPMG_non_CPMG_twoTE-1.84'+('_newrf' if item['source_variant']=='newrf' else '')+'.ppl')
        before,_=read_ppr(original)
        data=ordered_bytes(original.read_bytes(),source)
        original.write_bytes(data)
        after,_=read_ppr(original)
        assert before==after,'Parameter value changed: '+item['id']
        tag=item['id'][1:] if item['id'].startswith('T') else item['id']
        stem='FSE-DWI_10-18-2026_v184_test'+tag
        folder=OUT/stem;folder.mkdir(exist_ok=True)
        target=folder/(stem+'.ppr');target.write_bytes(data)
        record=dict(item,stem=stem,ppr=target.relative_to(OUT).as_posix(),
                    original_id=item['id'],ppr_sha256=hashlib.sha256(data).hexdigest(),
                    source=source.relative_to(ROOT).as_posix(),
                    source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    editable_variable_order_pass=True,parameter_values_unchanged=True,
                    full_mapping_status='PENDING_RERUN_AFTER_RECORD_ORDER_FIX',
                    vendor_console_acceptance='NOT_VERIFIED')
        (folder/'protocol_notes.json').write_text(json.dumps(record,indent=2)+'\n')
        manifest.append(record)
    out={'date':'2026-10-18','fix':'Editable :VAR records now follow actual PPL PARAMLIST order',
         'sequence_implementation_changed':False,'protocol_count':len(manifest),'protocols':manifest}
    (OUT/'manifest.json').write_text(json.dumps(out,indent=2)+'\n')
    with (OUT/'run_order.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['original_id','stem','source_variant','ppr','volumes','slices','optional'])
        w.writeheader()
        for r in manifest:w.writerow({k:r[k] for k in w.fieldnames if k!='slices'}|{'slices':str(r['slices'])})
    (OUT/'README.md').write_text('''# v1.84 console-order correction\n\nEach PPR has its own folder and matching file stem, following earlier scanning-day naming: `FSE-DWI_10-18-2026_v184_test.../FSE-DWI_10-18-2026_v184_test....ppr`.\n\nStart with `FSE-DWI_10-18-2026_v184_test02_stock_E8`. The reported line123 error came from editable PPR variables being out of PPL PARAMLIST order: v184_phase_on/bias/slope must precede echoes_to_discard. All100 PPRs now follow source order; values, rows, timing and PPL/RF implementations are unchanged. Latin-1 and CRLF are preserved. Original short-name copies were corrected too.\n\n`run_order.csv` maps old IDs to the organized files. Source-model validation is being rerun after this formatting fix; previous hashes apply to the earlier bytes. Vendor simulator acceptance has not yet been verified here. The original scientific plan, time ledger and outstanding hardware gates remain applicable.\n''',encoding='utf-8')
    zip_path=OUT.with_suffix('.zip')
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in OUT.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(OUT.parent))
    print('READY',zip_path.resolve())
    print('PPRs',len(manifest),'all editable orders checked; all numeric parameters unchanged')
    print('FIRST',OUT/manifest[0]['ppr'])

if __name__=='__main__':main()
