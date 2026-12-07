"""Read-only exact embedded T4 source-model frequency/phase diagnostics."""
import json
import oct18_timing as t
from dwfse.ppl.events import rf_pulses
out=[]
for z in ['+0','+1.2','-1.2','+2.8','-2.8']:
    tag='test4_phase_'+z+'mm_ph1_stock'
    it=t.map_embedded(tag,{'no_disacq':0},1)
    rf=[]
    for p in rf_pulses(it):
        if p.get('library'):
            rf.append({k:v for k,v in p.items() if k in ['frame','phase_deg','phase_units','frequency_hz','t_center','vars']})
    out.append(dict(tag=tag,adc=it.adc[0]['vars'],rf=rf[:2]))
(t.OUT/'oct18_phase_source_events.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
