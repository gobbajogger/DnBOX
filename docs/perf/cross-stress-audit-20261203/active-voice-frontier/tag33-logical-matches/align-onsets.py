from pathlib import Path
from collections import defaultdict,Counter
import json
D=Path(__import__("os").environ.get("LOGICAL_TRACE_ROOT",Path(__file__).parent))
root=D.parent
r=json.loads((root/'compare-hard.json').read_text())['hard']
arm=r['scores']['fallback']['arm']-33423360
period=33423360
stages=json.loads((root/'edge410/new-failed-stages.json').read_text())
def read(m):
 base=D/f'{m}-hard/run';hsh={};rows=defaultdict(list)
 for l in (base/'run.log').read_text().splitlines():
    if l.startswith('dnbox-logic,'):
      a=l.split(',');hsh[int(a[2])]=a[3:];continue
    if not l.startswith('dnbox-e410,'): continue
    _,t,core,spent,k,pc,v,*f=l.split(',')
    h={j:int(v) for j,v in map(lambda x:x.split('='),f)}
    rows[h['h']].append((int(t),int(core),int(spent),k,pc,int(v),h))
 return hsh,rows
def measure(m,e):
 hashd,d=read(m)
 c=stages[e]['shortcut'][0]['h']
 rows=d[c]
 def pick(pc,k='p',v=None):return [x for x in rows if x[4]==pc and x[3]==k and (v is None or x[5]==v)]
 seg=pick('01c3b8f4','w',0); B=pick('01c3b8f4','w',4); out=pick('0200cad8'); irq=pick('0206a940');close=pick('01c7c0dc','w'); mask=pick('01c3b5f4','w')
 first=irq[0][0]
 ph=(first-arm)%period/2880
 elapsed=lambda x:round((x[0]-first)/2880,3)
 return dict(h=c,starting_edge=(first-arm)//period,phase_us=round(ph,3),
   misses_physical=list(range((first-arm)//period+1,((close[-1][0] if close else out[-1][0])-arm)//period+1)),
   logical=[z[6]['d8'] for z in seg],n=[z[6]['j']&255 or 256 for z in seg],mask=[z[5] for z in mask],
   stage0=[elapsed(z) for z in seg],stage4=[elapsed(z) for z in B],emit=[elapsed(z) for z in out],close=[elapsed(z) for z in close],
   hashes=[hashd[z[6]['d8']] for z in seg],
   active_reverb=len(pick('0200489c')),reverb_entries=len(pick('02004862')))
o={}
for e,v in stages.items():
 if not v['shortcut_bytes']:continue
 c,b=measure('observe',e),measure('fallback',e)
 assert c['logical']==b['logical'] and c['n']==b['n'] and c['mask']==b['mask'],(e,c,b)
 o[e]=dict(shortcut=c,fallback=b,logical_state_equal=[x==y for x,y in zip(c['hashes'],b['hashes'])],
         delta_final_B_us=round(c['stage4'][-1]-b['stage4'][-1],2),delta_second_emit_us=round(c['emit'][-1]-b['emit'][-1],2))
print(json.dumps(o,indent=2))
