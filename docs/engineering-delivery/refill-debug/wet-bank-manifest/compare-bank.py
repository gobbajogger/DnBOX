"""Measure comparability of each heavy order at the same logical callback."""
import json,sys
from pathlib import Path
from bank_load import actual_wet
from bank_series import SERIES,capture_key
root=Path(__file__).resolve().parent

def parse(model,p,q,series='legacy'):
    key=capture_key(series,model,p,q)
    proof=json.loads((root/f'proof-{key}.json').read_text())
    assert proof['programs']==[p,q] and proof['model']==model
    seen={}
    for ln in (root/f'bank-{key}/run.log').read_text().splitlines():
        if not ln.startswith('dnbox-callback,'): continue
        _,mark,t,n,frame,us,late,g,applied,half,deadline,A,B=ln.split(',')
        frame=int(frame)
        k=(mark,frame)
        assert k not in seen
        seen[k]=(int(t),int(n),int(us),int(applied),A,B)
    return proof,seen
def same(model,p,q,series='legacy'):
    left,x=parse(model,p,q,series);right,y=parse(model,q,p,series)
    eligible=[]
    for (mark,frame),f in x.items():
        if mark!='end' or f[3] or not all((actual_wet(f[4],p),actual_wet(f[5],q))):continue
        r=y.get((mark,frame))
        if r is None or r[3] or not all((actual_wet(r[4],q),actual_wet(r[5],p))):continue
        assert f[1]==r[1] and left['verified_heavy'] and right['verified_heavy']
        f_start=x[('start',frame-512)]
        r_start=y[('start',frame-512)]
        if f_start[4:]!=(r_start[5],r_start[4]) or f[4:]!=(r[5],r[4]):continue
        eligible.append(dict(frame=frame,forward_us=f[2],mirror_us=r[2],difference_us=f[2]-r[2]))
    return dict(model=model,programs=[p,q],independent_misses=[j['dma']['dma_failed_edge_count'] for j in (left,right)],
       matched_full_frames=len(eligible),earliest_matched=eligible[0] if eligible else None)
if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('model',choices=('pro','elite'))
    cli.add_argument('programs',nargs='*',type=int)
    cli.add_argument('--series',choices=SERIES,default='legacy')
    cli_args=cli.parse_args()
    args=cli_args.programs
    if len(args)%2: raise SystemExit('preset pairs must be complete')
    for p,q in (zip(args[::2],args[1::2]) if args else ((863,637),(270,627))):
        print(json.dumps(same(cli_args.model,p,q,cli_args.series)))
