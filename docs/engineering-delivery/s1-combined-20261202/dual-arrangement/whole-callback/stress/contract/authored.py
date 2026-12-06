"""Pin authored #35/#38 schedules; validate terminal/native progress separately."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path("/tmp/dnperf")
DEFAULT=ROOT/"inputs/p35-38-arptrial.objects"
PIN="81cd17148bce3eca69454edd2dedbc744f990169142a3efb7936f32f8d103cc4"
NOTES=(48,52,55,59,62,65)

def insist(ok,msg):
    if not ok: raise ValueError(msg)

def generate(model,project,phase,clock):
    insist(model in ("elite","pro") and phase in (0,5),"invalid model or phase")
    insist(hashlib.sha256(project.read_bytes()).hexdigest()==PIN,"wrong authored project object")
    insist(clock in ("existing-play-key","external-usb-candidate"),"invalid clock recipe")
    usb=[(4400+phase+3*i,f"9{ch}{key:02x}58") for i,key in enumerate(NOTES) for ch in (1,2)]
    keys=f"{3550+phase}:SEQ PLAY,{3600+phase}:SEQ PLAY^"
    if clock=="external-usb-candidate":
        # Separate settings/fixture pin required (internal source ignores realtime messages).
        keys=""
        usb.append((3550+phase,"fa"))
        # 24 PPQN at exactly 125 BPM; 20 ms/tick, avoiding timestamp rounding.
        usb.extend((3570+phase+t*20,"f8") for t in range(995))
        usb.append((23500+phase,"fc"))
    usb.sort(key=lambda x:x[0])
    return dict(scope="authored-arp-native-discovery",programs=[35,38],model=model,
                duration_ms=24000,phase_ms=phase,clock=clock,keys=keys,
                midi=";".join(f"{t}:{event}" for t,event in usb),
                requires_external_source_fixture=clock=="external-usb-candidate",
                project_object_sha256=PIN)

def validate_terminal(e):
    insist(e.get("load_verified") is True and e.get("triggered_909_808")==[11,11]
           and e.get("loops")==5 and len(e.get("lanes",[]))==2,"full native arrangement absent")
    peaks=e.get("peak_909_808_A_B_BREAK",[])
    insist(len(peaks)==5 and all(type(v) is int and v>0 for v in peaks),"missing positive arrangement meter")
    for lane,program,room in zip(e["lanes"],(35,38),(.075,.185)):
        insist(lane.get("program")==program and lane.get("kind")==2 and lane.get("status")==1
               and lane.get("arp_on")==1 and lane.get("arp_fired") is True and lane.get("arp_held")==6,
               "unconfirmed native authored patch/ARP firing/held roots")
        insist(lane.get("delay_on")==1 and lane.get("delay_mix")==1
               and lane.get("room_on")==1 and abs(lane["room_mix"]-room)<1e-5
               and lane.get("pool_bytes",0)>0,"wrong factory wet values")
        # A gate-closed snapshot is valid but not progress; do not substitute
        # number of stored ARP notes for observed sounding voice count.
        actual=lane.get("roots")
        limit=1 if program==38 else 6
        insist(isinstance(actual,list) and len(actual)<=limit,"wrong actual rooted cohort")
    return dict(scope="authored-terminal-load-only", native_progress_verified=False,
                simultaneous_12_verified=False,release_verified=False)

def validate_progress(early,late,elf_sha):
    insist(early["elf_sha256"]==late["elf_sha256"]==elf_sha,"wrong observed ELF")
    insist(early["log_sha256"]==late["log_sha256"],"windows not from one raw run")
    insist(early["last_frame_exclusive"]<=late["first_frame"] and
           late["first_frame"]-early["last_frame_exclusive"]>=44100*4,
           "early/late windows not separated by a meaningful native interval")
    counts={}
    for name,o in (("early",early),("late",late)):
        insist(o.get("provenance")=="logical-render-frame-only","unexpected ledger semantics")
        for lane in ("lane_a","lane_b"):
            events=o[lane]
            insist(all(o["first_frame"]<=x[1]<o["last_frame_exclusive"] for x in events),
                   "accepted event outside native interval")
            ons=[x for x in events if x[-1]==1 and x[-2]>0]
            offs=[x for x in events if x[-1]==2 and x[-2]==0]
            insist(len({x[1] for x in ons})>=2 and len({x[1] for x in offs})>=2,
                   "need sustained accepted backend on/off progress")
            counts[f"{name}_{lane}"]=[len(ons),len(offs)]
    return dict(scope="authored-backend-progress-logical-render-samples",
                native_progress_verified=True, event_counts=counts,
                physical_dac_alignment_verified=False,
                simultaneous_12_verified=False,release_verified=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    plan=sub.add_parser("plan");plan.add_argument("model")
    plan.add_argument("--project",type=Path,default=DEFAULT)
    plan.add_argument("--phase",type=int,default=5)
    plan.add_argument("--clock",default="existing-play-key")
    t=sub.add_parser("terminal");t.add_argument("load",type=Path)
    pr=sub.add_parser("progress")
    pr.add_argument("log",type=Path);pr.add_argument("elf",type=Path)
    pr.add_argument("halves",nargs=4,type=int,metavar="HALF")
    a=p.parse_args()
    def read(path):return json.loads(path.read_text())
    try:
        if a.op=="plan": out=generate(a.model,a.project,a.phase,a.clock)
        elif a.op=="terminal":out=validate_terminal(read(a.load))
        else:
            hooks=Path("/workspace/scratch/3a7051e761a0/dnbox-arp-tail-worker/native-observer")
            sys.path.insert(0,str(hooks))
            from ledger import parse,digest
            elf=digest(a.elf)
            insist(elf=="a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a",
                   "logical backend observer only exists for exact Pro ELF")
            raw=a.log.read_text().splitlines()
            lo,end,late,last=a.halves
            options=dict(log_sha256=digest(a.log),elf_sha256=elf)
            out=validate_progress(dict(parse(raw,lo,end),**options),dict(parse(raw,late,last),**options),elf)
    except (ValueError,KeyError,OSError,TypeError) as e:p.exit(2,f"authored evidence invalid: {e}\n")
    print(json.dumps(out,sort_keys=True,allow_nan=False))
if __name__=="__main__":main()
