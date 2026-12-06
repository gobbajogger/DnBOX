"""Provenance adapter for the existing sealed same-stock route experiments."""
from hashlib import sha256
import json
from pathlib import Path

fw='f42f3fce6a5d631d5fa00cbff6d437c242f8f6a35fab132bb547882dc962eeb7'
cases={
 ('pair4',(419,826)): ((184832,185344),185088,363,0,
  'db77bbdb626d4863fa20145abfce68232cbb16df1bbe3d9345d05897d51f281d',
  '4c355cbc640a96cc8e2d2e274b331423d6c3722d7b13253015909be0ba7a4abe'),
 ('near',(17,346)): ((186368,186880),186368,369,1,
  '11e5292ab62abb94c32abb011ab583b1d16c1f6f7655312823ab11b50788d93e',
  'e6a800ec43246ffba4d6865be3f58aceb6d77f8256c37c67cb9079c29b89b55e'),
 ('near',(346,17)): ((185856,186368),185856,367,1,
  'db77bbdb626d4863fa20145abfce68232cbb16df1bbe3d9345d05897d51f281d',
  'e6a800ec43246ffba4d6865be3f58aceb6d77f8256c37c67cb9079c29b89b55e'),
}
def qualify(raw,series):
    order=tuple(raw['order'])
    if (series,order) not in cases:raise ValueError('unsupported workload')
    frame,span,edge,guard,tape,runner=cases[series,order]
    if ((tuple(raw['frame']),raw['changed_span'],raw.get('target_edge',363),raw['firmware_sha256'],
         raw['input_tape_sha256'],raw['runner_sha256'],raw['end_lane_signatures_equal'])
        !=(frame,span,edge,fw,tape,runner,True)):
        raise ValueError('different musical or build context')
    rows=raw['masks']
    found=[(a,b) for a,b in zip(*rows,strict=True) if a!=b]
    if found!=[([span,10],[span,6])] or not all(a[1]==10 for a in rows[0]):
        raise ValueError('not exactly one stock to alternate switch')
    prefix=raw['native_exact_prefix']
    if not (prefix[0]>=frame[1]//256 and prefix[1]>=edge and prefix[2]>=edge):
        raise ValueError('short control prefix')
    outs=[]
    for arm,mask in zip(('native','reroute'),(10,6),strict=True):
        x=raw[arm]
        k='failed_at_edge_363' if series=='pair4' else 'failed_at_target'
        if type(x[k]) is not bool or not (x['applied_guard']==guard and x['scored']==411
                and 0<=x['covered_bytes']<=4096 and x['callback_us']>0
                and (x[k] or x['covered_bytes']==4096)):
            raise ValueError('inadmissible target witness')
        outs.append(dict(mask=mask,callback_us=x['callback_us'],guard_active=bool(guard),
                         dma_miss=x[k],covered_bytes=x['covered_bytes'],all_misses=x['all_misses']))
    # Only the actually observed routes are eligible candidates; this isn't an assertion
    # that the third/fourth stock routing branches or their workload are interchangeable.
    key='pro:'+':'.join(map(str,(*order,*frame,span,guard)))+':'+tape+':'+runner
    return dict(state_key=key,pair_id=key,series=series,board='pro',order=order,frame=frame,span=span,
                legal_job_mask=14,masks=[10,6],current=outs[0],alternate=outs[1])

def main():
    for path,series,expected in [
        ('pair4-route-counterfactual.json','pair4','103405bcb2289f32d0e5ab64dfd1e94fc042c3a175c78a68f67315181b60b26f'),
        ('near-route-counterfactual.jsonl','near','ad0f65b61eed8f0d27e09b54da41854762238644899389937f52e3dee4f064ea')]:
        data=Path(path).read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError(f'{path}: wrong receipt hash')
        for l in data.splitlines():
            print(json.dumps(qualify(json.loads(l),series)))
if __name__=='__main__':main()
