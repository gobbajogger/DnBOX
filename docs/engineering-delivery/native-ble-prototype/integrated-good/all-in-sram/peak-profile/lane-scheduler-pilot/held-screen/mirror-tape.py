#!/usr/bin/env python3
"""Mirror Bass A/B MIDI channels without altering timing, event order, or gesture data."""
import argparse,collections,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('input',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
data=json.loads(a.input.read_text())
orig=data['events']
def swap(events):
    result=[]
    for t,h in events:
        msg=bytearray.fromhex(h)
        assert len(msg)==3 and msg[0]&15 in (1,2) and msg[0]&240 in (128,144,176,224)
        msg[0]^=3
        result.append([t,msg.hex()])
    return result
def sha(events): return hashlib.sha256((';'.join(f'{t}:{h}' for t,h in events)+'\n').encode()).hexdigest()
mir=swap(orig)
same=collections.Counter(tuple(x) for x in orig)&collections.Counter(tuple(x) for x in mir)
assert swap(mir)==orig and len(orig)==len(mir)==256
assert [x[0] for x in orig]==[x[0] for x in mir]
assert data['window_ms']==[4500,64500]
assert sha(orig)=='76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be'
print(json.dumps({'events':len(orig),'invariant_timestamp_and_midi_records':sum(same.values()),
    'original_tape':sha(orig),'mirrored_tape':sha(mir),'window_ms':data['window_ms']},indent=2))
data['events']=mir
a.output.write_text(json.dumps(data,indent=2)+'\n')

