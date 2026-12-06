import json,sys,pathlib
p=pathlib.Path(sys.argv[1])
def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]
def geom(row):
    return [s["frames"] for s in row["spans"]]
def sum_delta(row,left,right):
    return round(sum(s[left]-s[right] for s in row['spans']),3)
out={}
for m in ('elite','pro'):
    one=read(p/'sole-827'/f'{m}.blocks')
    both=read(p/'stage-827'/f'{m}.blocks')
    worst=max(both,key=lambda x:x['last_us'])
    pair=[row for row in one if geom(row)==geom(worst) and all(s['mask']==3 for s in row['spans'])]
    assert worst['seq']==378 and len(pair)==1
    pair=pair[0]
    assert pair['covered_bytes']==4096 and worst['covered_bytes']==2048
    out[m]={'max_single':max(one,key=lambda x:x['last_us']),
            'same_geometry_single':pair,'worst_twin':worst,
            'single_A_work_us':sum_delta(pair,'bass_A','begin'),
            'twin_A_work_us':sum_delta(worst,'bass_A','begin'),
            'single_kits_publish_us':sum_delta(pair,'mix_2','begin'),
            'twin_kits_publish_us':sum_delta(worst,'mix_2','begin')}
print(json.dumps(out,indent=2))
