import ast
import json
import sys
import hashlib

TICK=2_880_000
ROOTS=(48,52,55,59,62,65)
INITIAL=tuple(f'{4400+3*i}:{s:02x}{p:02x}58' for i,p in enumerate(ROOTS) for s in (0x91,0x92))
PAIRS=((5650,5746,0,48),(6250,6346,1,52),(6900,6996,0,65),(7350,7446,1,59))
EDGES=tuple(x for off,on,l,p in PAIRS for x in (f'{off}:{0x81+l:02x}{p:02x}00',f'{on}:{0x91+l:02x}{p:02x}58'))
UI=(('PARA',5030,1),('FX',5500,3),('SEQ',5970,8),('PARA',6440,1),('FX',6910,3),('SEQ',7380,8))
WATCH=((0x01c3b8f4,4),)+tuple((p+i*184+o,1) for p in (0x01c61e88,0x01c63368) for i in range(6) for o in (940,941))+((0x01c4824c,1),)
TIMES=[4875]+list(range(5000,7376,125))+[7510,7750]
import re

def compose(keys, usb, trans):
    expected='3550:SEQ PLAY,3600:SEQ PLAY^,'+','.join(f'{t}:{k},{t+60}:{k}^' for k,t,_ in UI)
    packets=usb.strip().split(';')
    if keys.strip()!=expected:
        raise ValueError('UI tape must have one exact Play press/release and six navigation taps')
    if tuple(trans.split(';'))!=INITIAL+EDGES:
        raise ValueError('transition source changed')
    if hashlib.sha256((usb.strip()+'\n').encode()).hexdigest()!='88a3739211950823ddc8db4b67ad8249d700908afd9d6c133e667123ca6a09ac':
        raise ValueError('USB packet source changed (including initialization or typed requests)')
    return dict(keys=expected,
        usb=';'.join(sorted(packets+list(EDGES),key=lambda item:int(item.split(':',1)[0]))),
        watch=','.join(f'{a:08x}:{s}' for a,s in WATCH))

def watch_records(lines):
    for line in lines:
        if not line.startswith('dnbox-stage '):
            continue
        _,tick,addr,_,raw=line.split(maxsplit=4)
        a=int(addr,16)
        if a not in (WATCH[0][0],WATCH[-1][0]):
            continue
        v=ast.literal_eval(raw)
        if len(v)!=len(WATCH) or not all(type(x) is int for x in v):
            raise ValueError('unexpected combined image monitor geometry')
        if a==WATCH[-1][0]: yield 'ui',int(tick),v[-1]
        elif v[0]==0: yield 'voice',int(tick),[list(zip(v[1+12*i:13+12*i:2],v[2+12*i:13+12*i:2])) for i in range(2)]

def validate_voice(rows):
    def held(lane):
        return sorted(lane)==[(p,1) for p in ROOTS]
    rows=list(rows)
    count=[len({tick for tick,ls in rows if a*TICK<=tick<b*TICK and all(map(held,ls))})
           for a,b in ((4550,5500),(7600,8400))]
    if min(count)<10:
        raise ValueError('missing sustained 12-voice stage snapshots')
    found=[]
    for off,on,lane,pitch in PAIRS:
        # As certified by raw slot index, voice stage and the unaffected lane.
        paired=[]
        for released_tick,ls in rows:
            if not off*TICK<=released_tick<on*TICK or not held(ls[1-lane]):
                continue
            own=ls[lane]
            if sorted(own)!=[(p,2 if p==pitch else 1) for p in ROOTS]:
                continue
            slot=own.index((pitch,2))
            for applied_tick,back in rows:
                if on*TICK<=applied_tick<(on+85)*TICK and back[1-lane]==ls[1-lane] and back[lane]==own[:slot]+[(pitch,1)]+own[slot+1:]:
                    paired.append((released_tick,applied_tick,slot))
        if not paired:
            raise ValueError(f'missing same-owner/slot transition at {off} / {on}')
        released,applied,slot=min(paired)
        found.append(dict(source='USB MIDI / native held voice slot',lane=lane,root=pitch,slot=slot,
            off_requested_ms=off,on_requested_ms=on,release_tick=released,retrigger_tick=applied))
    return dict(sustained_12_voice_stage_snapshots=count,voice_stage_transitions=found)

def validate_midi_enqueue(lines):
    notes=[]
    for l in lines:
        m=re.fullmatch(r'\[\s*(\d+) ms\] usb out:\s*((?:(?:8[12]|9[12])\s+)(?:[0-9a-f]{2}\s+)[0-9a-f]{2})\s*',l,re.I)
        if m: notes.append((int(m[1]),''.join(m[2].lower().split())))
    expected=[(int(t),hex_) for t,hex_ in (x.split(':') for x in INITIAL+EDGES)]
    if len(notes)!=len(expected) or [b for _,b in notes]!=[b for _,b in expected]:
        raise ValueError('USB MIDI injection is not the exact initial notes and four off/on edges')
    if not all(0<=a-b<=85 for (a,_),(b,_) in zip(notes,expected)):
        raise ValueError('USB MIDI polling timestamps miss their scheduled windows')
    return notes

if __name__=='__main__':
    from pathlib import Path
    import navigation
    if sys.argv[1]=='compose':
        keys,usb,trans=[Path(p).read_text() for p in sys.argv[2:5]]
        print(json.dumps(compose(keys,usb,json.loads(trans)['midi']),indent=2))
    elif sys.argv[1]=='witness':
        lines=Path(sys.argv[2]).read_text().splitlines()
        obs=list(watch_records(lines))
        voices=validate_voice((t,v) for k,t,v in obs if k=='voice')
        crops=json.loads(Path(sys.argv[3]).read_text())
        ui=navigation.accept([(t,v) for k,t,v in obs if k=='ui'],crops)
        print(json.dumps(dict(voices=voices,ui=ui,midi_enqueued=validate_midi_enqueue(lines)),indent=2))
    else: raise SystemExit(2)
