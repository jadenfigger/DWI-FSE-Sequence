"""Planning-only row tables and source-flow time ledger; does not emit scanner PPRs."""
from pathlib import Path
import csv
import json
import numpy as np

OUT = Path(__file__).parent
AXES = [(1,0,0),(0,0,1),(0,1,0)]
BODY = [(1,1,1),(1,1,-1),(1,-1,1),(1,-1,-1)]


def build(orientations):
    rows=[]
    def add(b,d,role):
        u=np.asarray(d,dtype=float); u/=np.linalg.norm(u)
        weights=np.rint(u*1000).astype(int)
        assert 902500 <= int(weights@weights) <= 1102500
        rows.append(dict(row=len(rows)+1,b_requested_s_mm2=b,x=weights[0],y=weights[1],z=weights[2],
                         unit_x=u[0],unit_y=u[1],unit_z=u[2],
                         Delta_us=30000,delta_us=4000,role=role))
    add(10,(1,0,0),'reference')
    for j,d in enumerate(orientations):
        neg=tuple(-v for v in d)
        for b,u in [(300,d),(300,neg),(1000,neg),(1000,d)]:
            add(b,u,'diffusion')
        # Four reference slots including first/final, distributed through both tables.
        if j in ((0,1,2) if len(orientations)==3 else (1,3,6)):
            add(10,(1,0,0),'reference')
    assert len(rows)==4+4*len(orientations)
    return rows


def main():
    report={}
    for name,oris in [('pilot16',AXES),('conditional_tuesday32',AXES+BODY)]:
        rows=build(oris)
        with (OUT/f'oct18_recommended_{name}_rows.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        u=np.array([np.array(d)/np.linalg.norm(d) for d in oris])
        design=np.array([[x*x,y*y,z*z,2*x*y,2*x*z,2*y*z] for x,y,z in u])
        times=[]
        for pe,etl in [(128,8),(128,16),(64,16)]:
            for passes in [1,2]:
                n=len(rows)*passes
                seconds=(n*(pe//etl+1)+4)*2
                times.append(dict(PE=pe,ETL=etl,passes_in_one_PPR=passes,volumes=n,TR_ms=2000,
                                  dummy_TRs_once=4,duration_s=seconds,
                                  duration=f'{seconds//60}:{seconds%60:02d}'))
        report[name]=dict(rows=len(rows),directions_signed=2*len(oris),unique_orientations=len(oris),
                          tensor_design_rank=int(np.linalg.matrix_rank(design)),times=times)
    assert report['pilot16']['tensor_design_rank']==3 # axis-only diagnostic, not a full tensor.
    assert report['conditional_tuesday32']['tensor_design_rank']==6
    (OUT/'oct18_recommended_protocol_times.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=='__main__': main()
