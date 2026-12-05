"""Resumable corrected-runner queue for all 906 forced-wet preset IDs."""
from collections import Counter
import argparse, csv, fcntl, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parent
pack='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
runner='673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e'
manifest='2f4e7dbf42fb8676c846f18c205b894c3aeec977f4f31e6427b127ef6fa6170d'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(doc):
    if (doc.get('schema'),doc.get('pack_sha256'),doc.get('status'))!=('s1-native-bank-screen-plan-1',pack,'planned_only'):
        raise ValueError('unexpected plan')
    rows=doc.get('rows',[])
    if len(rows)!=1812:raise ValueError('incomplete bank plan')
    expected=[(m,i,l) for m in ('pro','elite') for i in range(1,907) for l in ('bass_a','bass_b')]
    keys=Counter()
    for i in range(0,len(rows),2):
        a,b=rows[i:i+2]
        for x in (a,b):
            if (x.get('status'),x.get('profile'),x.get('duration_ms'))!=('not_run','stress',8500):
                raise ValueError('invalid workload')
            for k in ('bass_a','bass_b'):keys[x['model'],x[k],k]+=1
        if not (a['bass_a']!=a['bass_b'] and (a['model'],a['pair'],a['bass_a'],a['bass_b'])==
                (b['model'],b['pair'],b['bass_b'],b['bass_a'])):
            raise ValueError('mirror mismatch')
    if keys!=Counter(expected):raise ValueError('coverage is not exactly one of each preset/model/lane')
    return rows

def canonical_tape(reverse):
    a,b=('92','91') if reverse else ('91','92')
    return ('3550:SEQ PLAY,3600:SEQ PLAY^\n'+';'.join(
       f'{time}:{channel}{note}58' for time,note in ((3900,'30'),(4900,'34'),(4900,'37'),
       (4900,'3b'),(4900,'3e'),(4900,'41')) for channel in (a,b))+'\n').encode()

def atomic(p,data):
    temp=p.with_name(p.name+'.pending')
    temp.write_bytes(data);temp.replace(p)

def validate_result(data,r,fixture,reverse):
    x=json.loads(data)
    if (x.get('model'),x.get('programs'),x.get('profile'),x.get('firmware_arm'),
        x.get('runner_sha256'),x.get('fixture_hash'),x.get('tape_hash'))!=(
        r['model'],[r['bass_a'],r['bass_b']],'stress','stock',runner,sha(fixture),
        hashlib.sha256(canonical_tape(reverse)).hexdigest()):
        raise RuntimeError('result provenance differs')
    if type(x['verified_heavy']) is not bool:raise RuntimeError('unscored row')
    return x

def paths(rows,i):
    r=rows[i];m,a,b=r['model'],r['bass_a'],r['bass_b']; k=f'{m}-{a}-{b}'
    scene=root/f'fixture/STRESS_POLYWET-{a}-{b}.objects'
    out=root/'whole-bank-receipts'/f'{k}.json'
    return r,m,str(a),str(b),scene,out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--max-new',type=int,default=8)
    a=p.parse_args()
    if not 1<=a.max_new<=64:raise ValueError('invalid work budget')
    plan=root/'fixture/stress.csv'
    if sha(plan)!=manifest or sha(root/'fixture/s1-906.pack')!=pack:raise RuntimeError('wrong plan or bank')
    rows=validate(json.loads(plan.read_text()))
    dst=root/'whole-bank-receipts'
    if not a.execute:
        valid=[]
        for i in range(len(rows)):
            r,m,x,y,scene,out=paths(rows,i)
            if out.exists():valid.append(validate_result(out.read_bytes(),r,scene,bool(i%2)))
        admitted=sum(x['verified_heavy'] for x in valid)
        print(json.dumps(dict(queued=len(rows),scored=len(valid),verified_heavy=admitted,
            rejected_load=len(valid)-admitted,pending=len(rows)-len(valid),plan_sha256=manifest)))
        return
    with (root/'bank-shard.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        dst.mkdir(exist_ok=True)
        started=0
        for i in range(len(rows)):
            r,m,x,y,scene,out=paths(rows,i)
            rev=bool(i%2)
            if out.exists():
                validate_result(out.read_bytes(),r,scene,rev);continue
            k=f'{m}-{x}-{y}'
            old=root/f'proof-bank-rebuilt-{k}.json'
            if old.exists() and scene.exists():
                try: validate_result(old.read_bytes(),r,scene,rev)
                except RuntimeError: pass
                else:
                    if (root/f'bank-strict-peer-rebuilt-bank-{k}'/'dma.jsonl').is_file():
                        old_scored=subprocess.check_output([sys.executable,'-B',root/'score-bank-pro.py',x,y,'--series','corrected','--model',m])
                        if old_scored!=old.read_bytes():raise RuntimeError(f'{k}: reference receipt differs')
                        atomic(out,old_scored); continue
            if started>=a.max_new: continue
            if shutil.disk_usage(root).free<(256+8) << 20:
                print(json.dumps(dict(status='storage_pause',minimum_free_mib=264)),flush=True);break
            if not scene.exists():
                env=dict(os.environ,DNBOX_FIXTURE_STRESS_POLYWET='1',DNBOX_FIXTURE_PRESET_B=y)
                for name in ('DNBOX_FIXTURE_PRESERVE_FACTORY','DNBOX_FIXTURE_AUTHORED_ARP'):env.pop(name,None)
                tmp=scene.with_suffix('.objects.pending')
                subprocess.run([root/'fixture/make-bank-project','2','2','2',tmp,
                    root/'fixture/s1-906.pack','1',x,'85'],env=env,check=True)
                tmp.replace(scene)
            raw=root/f'bank-batch-corrected-{k}'
            if not raw.exists():
                subprocess.run(['bash',root/'launch-bank-batch.sh',m,x,y,'reverse' if rev else 'forward','corrected'],check=True)
                started+=1
            result=subprocess.check_output([sys.executable,'-B',root/'score-bank-batch.py',x,y,'--series','corrected','--model',m])
            receipt=validate_result(result,r,scene,rev)
            atomic(out,result)
            print(json.dumps(dict(status='verified_heavy' if receipt['verified_heavy'] else 'rejected_load',
                index=i+1,total=len(rows),model=m,order=[int(x),int(y)],name=out.name)),flush=True)
if __name__=='__main__':main()
