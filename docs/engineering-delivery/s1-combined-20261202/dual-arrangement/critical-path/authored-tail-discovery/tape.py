#!/usr/bin/env python3
"""Generate hash-bound strict-runner USB MIDI and discovery observation windows."""
import argparse, hashlib, json, sys
from pathlib import Path
NOTES = (48,52,55,59,62,65)
MODES = ("authored-dual", "held-tail")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(mode, phase, duration, model, programs, fixture):
    short_arp = mode=="authored-dual" and duration==8500
    if mode not in MODES or model not in ("pro","elite") or not 0 <= phase <= 10 or (duration < 24000 and not short_arp):
        raise ValueError("require phase +0..+10 ms and authored 8.5 s or at least 24 s")
    if len(programs)!=2 or any(type(p) is not int or not 0<=p<=906 for p in programs):
        raise ValueError("invalid A/B preset")
    if mode=="authored-dual" and not all(programs) or mode=="held-tail" and not any(programs):
        raise ValueError("expected two ARPs or at least one held Synth One lane")
    # Existing production project objects, never generated from the observed load.
    fixture_hash=sha(fixture)
    events=[]
    def send(when, on, order=NOTES, stagger=3):
        for lane,p in enumerate(programs):
            if p:
                for index, note in enumerate(order):
                    events.append((when+phase+index*stagger+(0 if short_arp else 2*lane),
                                   f'{(0x91 if on else 0x81)+lane:02x}{note:02x}{88 if on else 0:02x}'))
    send(4400, True)
    names=[("attack",4400,4600),("held",4600,8200)]
    if short_arp:
        names=[("attack",4400,4600),("held",4600,5200),
               ("authored_arp_early",5200,6500),("authored_arp_late",6500,8300)]
    elif mode=="authored-dual":
        names.append(("authored_arp_early",8200,12000))
        names.append(("authored_arp_late",16000,duration-phase-500))
    else:
        send(8200, False)
        send(17500, True, tuple(reversed(NOTES)), 61)
        send(20100, False, NOTES, 13)
        names.extend([("release",8200,10000),("late_tail",10000,17450),
                      ("staggered_retrigger",17500,18200),("retrigger_held",18200,20100),
                      ("post_release_idle",20100,duration-phase-500)])
    events.sort(key=lambda e:e[0])
    midi=";".join(f"{t}:{data}" for t,data in events)
    return dict(schema="dnbox-discovery-tape-v1",classification="discovery-only",
                mode=mode,phase_ms=phase,duration_ms=duration,model=model,programs=programs,
                fixture_file=fixture.name,project_object_sha256=fixture_hash,
                keys=f"{3550+phase}:SEQ PLAY,{3600+phase}:SEQ PLAY^",
                midi=midi,midi_sha256=hashlib.sha256(midi.encode()).hexdigest(),
                windows=[dict(name=name,start_ms=a+phase,end_ms=b+phase) for name,a,b in names])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=MODES);p.add_argument("project",type=Path)
    p.add_argument("model",choices=("pro","elite"))
    p.add_argument("programs",nargs=2,type=int)
    p.add_argument("--phase",type=int,default=0);p.add_argument("--duration",type=int,default=24000)
    a=p.parse_args()
    try:
        data=build(a.mode,a.phase,a.duration,a.model,a.programs,a.project)
    except (ValueError,OSError) as e:
        p.exit(2,f"tape: {e}\n")
    print(json.dumps(data,sort_keys=True))
if __name__=="__main__":
    main()
