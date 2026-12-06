"""Read paired held workload from exact ELF, RAM and pre-run staged project."""
import argparse, hashlib, json, sys
from pathlib import Path
ROOT=Path("/tmp/dnperf")
sys.path.insert(0,"/tmp/dnbox-wet-unlike-fixture-worker/matrix-170")
from native_load_profiles import read_evidence,verify_project_seed
import math,os
PINS={(655, 460): '6a0fe558f502077fb00d7c65b8fc1e3c240ac5534dc4fe37791af510b1d3a07f', (460, 655): '19aa8453918b4f13b66bc778c57840ab5bfef37ba35f75d45f9d777816deab99'}
def verify(e, a, b):
    if (a,b) not in ((655,460),(460,655)):
        raise ValueError("expected ordered #655/#460 pair")
    if e.get("triggered_909_808")!=[11,11] or e.get("loops")!=5:
        raise ValueError("expected all kit rows and all five BREAKs")
    peaks=e.get("peak_909_808_A_B_BREAK",[])
    if len(peaks)!=5 or any(type(v) is not int or v<=0 for v in peaks):
        raise ValueError("arrangement meter inactive")
    mixes={655:(1.0,.29),460:(1.0,1.0)}
    for lane,p in zip(e["lanes"],(a,b),strict=True):
        for key,value in dict(kind=2,status=1,program=p,arp_on=0,active_voices=6,
                              roots=[48,52,55,59,62,65],room_on=1.,delay_on=1.).items():
            if lane[key]!=value:
                raise ValueError(f"wrong #{p} {key}")
        if type(lane["pool_bytes"]) is not int or lane["pool_bytes"]<=0:
            raise ValueError("missing wet pool")
        if any(not math.isclose(lane[k],v,rel_tol=0,abs_tol=1e-5)
               for k,v in zip(("room_mix","delay_mix"),mixes[p])):
            raise ValueError("factory wet values changed")
    return e
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("a",type=int);p.add_argument("b",type=int)
    for name in ("elf","ram","project","seed_nor"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    try:
        obj=a.project.read_bytes();nor=a.seed_nor.read_bytes()
        checksum=hashlib.sha256(obj).hexdigest()
        if checksum!=PINS[(a.a,a.b)]:
            raise ValueError("wrong ordered source project")
        verify_project_seed(obj,nor)
        e=read_evidence((ROOT/"layout/target-layout.bin").read_bytes(),a.elf,a.ram.read_bytes(),os.environ["DNBOX_NM"])
        e=verify(e,a.a,a.b)
        e.update(load_verified=True,project_object_sha256=checksum,
                 seed_nor_sha256=hashlib.sha256(nor).hexdigest())
    except (ValueError,KeyError,OSError) as ex:
        p.exit(2,f"load check: {ex}\n")
    print(json.dumps(e,allow_nan=False,sort_keys=True))
if __name__=="__main__":main()
