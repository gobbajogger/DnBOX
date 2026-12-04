from pathlib import Path
from statistics import median
import json
d=Path(__file__).resolve().parent
start=json.loads((d/'onset-receipt.json').read_text())['start']
end=json.loads((d/'onset-receipt.json').read_text())['end']
reports=[]
for i,line in enumerate((d/'stage-receipt.jsonl').read_text().splitlines()):
    r=json.loads(line)
    x,y=start[i][1],end[i][1]
    sub=[]
    for tick,core,spent,addr,value,cb,frame,arg,phase,mask,job in r['rows']:
        tick,core,value,cb,frame,arg=map(int,(tick,core,value,cb,frame,arg))
        if cb!=338 or not x<=tick<=y:continue
        us=round((tick-x)/2880,3)
        if addr=='01c3b8f0':
            assert core==0
            sub.append({'t':us,'frame':frame,'n':(value&255) or 256,'off':(value>>20)&255,'masks':[],'stages':[]})
        elif sub and addr=='01c3b5f4':
            sub[-1]['masks'].append([us,value])
        elif sub and addr=='01c3b8f4' and value:
            sub[-1]['stages'].append([us,core,value,int(spent)])
    assert len(sub)>=2
    reports.append(sub)
    print(json.dumps(dict(lane=r['order'],subspans=sub)))
for f,m in zip(*reports):
    print('span',f['n'],m['n'],'at',f['frame'],m['frame'],'maps',f['masks'],m['masks'])
