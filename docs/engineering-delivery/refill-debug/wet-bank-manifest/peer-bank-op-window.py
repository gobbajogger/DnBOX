from pathlib import Path
import json,sys
d=Path(__file__).resolve().parent
arm,p,q=sys.argv[1:]
proof=json.loads((d/f'proof-bank-peer-reference-{arm}-{p}-{q}.json').read_text())
target=proof['first_full']
assert proof['verified_heavy']
stock=d/f'bank-peer-reference-{arm}-{p}-{q}'
rows=[r.split(',') for r in (stock/'run.log').read_text().splitlines() if r.startswith('dnbox-callback,')]
beg=[r for r in rows if r[1]=='start' and int(r[3])+1==target['callback'] and int(r[4])+512==target['frame']]
end=[r for r in rows if r[1]=='end' and int(r[3])==target['callback'] and int(r[4])==target['frame']]
assert len(beg)==len(end)==1 and int(end[0][2])==target['end_tick']
print(','.join(str(x) for x in (target['callback'],beg[0][2],end[0][2])))
