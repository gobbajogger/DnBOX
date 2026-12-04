"""Run one bounded, resumable shard of the pinned forced-wet bank screen."""
import argparse,csv,fcntl,json,os,shutil,subprocess,sys
from pathlib import Path
from collections import Counter
from bank_series import SERIES,capture_key
root=Path(__file__).resolve().parent
PACK='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
def select(doc,shard):
    if doc.get('schema')!='s1-native-bank-screen-plan-1' or doc.get('pack_sha256')!=PACK:
        raise ValueError('unexpected manifest or bank')
    rows=[r for r in doc.get('rows',[]) if r.get('shard')==shard]
    if len(rows)!=6 or not all(r.get('status')=='not_run' and r.get('profile')=='stress' and
            r.get('duration_ms')==8500 and r.get('model') in ('pro','elite') and
            all(type(r.get(k)) is int and 1<=r[k]<=906 for k in ('bass_a','bass_b')) and
            r['bass_a']!=r['bass_b'] and type(r.get('pair')) is int and 1<=r['pair']<=453 for r in rows):
        raise ValueError('shard must contain six legitimate pending stress replays')
    seen=Counter((r['pair'],r['model']) for r in rows)
    if list(seen.values())!=[2,2,2]:
        raise ValueError('each selected model/preset pair must be complete')
    for a,b in zip(rows[::2],rows[1::2]):
        if (a['model'],a['pair'],a['bass_a'],a['bass_b'])!=(b['model'],b['pair'],b['bass_b'],b['bass_a']):
            raise ValueError('mirror order is missing or split')
    return rows
def canonical(rows,table):
    with table.open() as f:
        pairs={int(r['pair']):(int(r['program_first']),int(r['program_second'])) for r in csv.DictReader(f)}
    for idx,r in enumerate(rows):
        want=pairs[r['pair']]
        if idx%2: want=want[::-1]
        if (r['bass_a'],r['bass_b'])!=want:
            raise ValueError(f"pair {r['pair']} does not match canonical order")
def ensure_space(free,remaining):
    # Current raw rows consume about 5 MiB. Budget 8 MiB each and stop
    # before any new capture if the underlying lab is close to full.
    if free < (256 + 8 * remaining) << 20:
        raise RuntimeError('not enough space for this shard; existing captures preserved')
def execute(rows,wait=False,series='legacy'):
    with (root/'bank-shard.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|(0 if wait else fcntl.LOCK_NB))
        for i,r in enumerate(rows):
            model,a,b=r['model'],str(r['bass_a']),str(r['bass_b'])
            stem=capture_key(series,model,a,b)
            scene=root/f'fixture/STRESS_POLYWET-{a}-{b}.objects'
            if not scene.exists():
                env=dict(os.environ,DNBOX_FIXTURE_STRESS_POLYWET='1',DNBOX_FIXTURE_PRESET_B=b)
                env.pop('DNBOX_FIXTURE_PRESERVE_FACTORY',None)
                env.pop('DNBOX_FIXTURE_AUTHORED_ARP',None)
                subprocess.run([root/'fixture/make-bank-project','2','2','2',scene,
                    root/'fixture/s1-906.pack','1',a,'85'],env=env,check=True)
            # A raw directory is not evidence. Score it again, and do not clobber
            # an interrupted or invalid run. Capture a retry manually elsewhere.
            raw=root/f'bank-{stem}'
            if not raw.exists():
                ensure_space(shutil.disk_usage(root).free,len(rows)-i)
                subprocess.run(['bash',root/'launch-bank-row.sh',model,a,b,'reverse' if i%2 else 'forward',series],check=True)
            result=subprocess.check_output([sys.executable,'-B',root/'score-bank-pro.py',a,b,'--model',model,'--series',series])
            proof=json.loads(result)
            if proof.get('model')!=model or proof.get('programs')!=[int(a),int(b)]:
                raise RuntimeError(f'{stem}: wrong result')
            out=root/f'proof-{stem}.json'
            pending=root/f'proof-{stem}.pending'
            pending.write_bytes(result)
            pending.replace(out)
            status='verified-load' if proof['verified_heavy'] else 'rejected-load'
            print(json.dumps(dict(status=status,series=series,model=model,programs=[int(a),int(b)],path=out.name)),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('shard',type=int);p.add_argument('--execute',action='store_true');p.add_argument('--wait',action='store_true');p.add_argument('--series',choices=SERIES,default='legacy')
    a=p.parse_args()
    rows=select(json.loads((root/'fixture/stress.csv').read_text()),a.shard)
    canonical(rows,root/'draft/docs/engineering-delivery/refill-debug/wet-bank-manifest/pairs.csv')
    if a.execute: execute(rows,a.wait,a.series)
    else: print(json.dumps(rows))
if __name__=='__main__':main()
