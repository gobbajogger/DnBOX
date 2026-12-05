"""Join, independently re-score, and classify all locally available K2-only rows."""
from collections import defaultdict
from pathlib import Path
import json,re,subprocess,sys
def score(script,p,q,m,stored):
    actual=subprocess.check_output([sys.executable,'-B',script,p,q,'--series','corrected','--model',m])
    if actual!=stored.read_bytes():raise ValueError(f'{stored}: unverified result bytes')
    return json.loads(actual)
def prove(r):
    assert isinstance(r['verified_heavy'],bool)
    return r['verified_heavy']
rows=[]
for path in sorted(Path('.').glob('proof-bank-k2-*.json')):
    pat=re.fullmatch(r'proof-bank-k2-(elite|pro)-(\d+)-(\d+)\.json',path.name)
    if not pat:continue
    m,p,q=pat.groups()
    k=f'{m}-{p}-{q}'
    baseline=Path(f'proof-bank-rebuilt-{k}.json')
    script='score-bank-pro.py'
    if not baseline.exists():baseline=Path(f'whole-bank-receipts/{k}.json');script='score-bank-batch.py'
    a=score('score-bank-k2.py' if m=='pro' else 'score-bank-k2-elite.py',p,q,m,path)
    if not baseline.exists():
        rows.append(dict(model=m,order=[int(p),int(q)],verdict='missing_rebuilt_stock',candidate=str(path)))
        continue
    # Some imported queue rows may point to a re-scored older raw capture.
    if script=='score-bank-batch.py' and not Path(f'bank-batch-corrected-{k}/dma.jsonl').exists():
        script='score-bank-pro.py'
    b=score(script,p,q,m,baseline)
    if any(b[key]!=a[key] for key in ('runner_sha256','fixture_hash','tape_hash')):
        rows.append(dict(model=m,order=[int(p),int(q)],verdict='unmatched_input',candidate=str(path),stock=str(baseline)))
        continue
    eb,ea=(set(r['dma']['failed_edges']) for r in (b,a))
    comparable=prove(a) and prove(b) and a['first_full']['frame']==b['first_full']['frame']
    rows.append(dict(model=m,order=[int(p),int(q)],verdict='matched_load' if comparable else 'incomplete_load',
        first_musical_frame=[r.get('first_full',{}).get('frame') for r in (b,a)],
        peak_us=[r['playback_peak_us'] for r in (b,a)],misses=[len(eb),len(ea)],guard=[r['guard_count'] for r in (b,a)],
        added=sorted(ea-eb),recovered=sorted(eb-ea),stock=str(baseline),candidate=str(path)))
for row in rows: print(json.dumps(row))
