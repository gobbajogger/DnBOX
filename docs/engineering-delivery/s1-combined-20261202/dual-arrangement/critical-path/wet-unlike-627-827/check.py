"""Strict dual wet workload check on the actual board ELF/RAM; not timing."""
import argparse, json, math, subprocess, sys
from pathlib import Path
ROOT=Path("/tmp/dnperf")
CHECK=ROOT/"src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/check-load.py"

def verify(load, programs):
    if load.get("load_verified") is not True or load.get("loops")!=5 or load.get("triggered_909_808")!=[11,11]:
        raise ValueError("missing full kits or five BREAK loops")
    expected={627:(.775,.755),827:(.131122,.0551219)}
    for p,lane in zip(programs,load["lanes"],strict=True):
        if lane["program"]!=p or lane["roots"]!=[48,52,55,59,62,65] or lane["arp_on"]!=0:
            raise ValueError("wrong held preset, roots or ARP")
        if lane["delay_on"]!=1.0 or lane["room_on"]!=1.0 or lane["pool_bytes"]<=0:
            raise ValueError("wet settings or pool missing")
        pair=(lane["room_mix"],lane["delay_mix"])
        if not all(math.isclose(a,b,rel_tol=0,abs_tol=1e-5) for a,b in zip(pair,expected[p])):
            raise ValueError("wrong exact preset wet mix")
    return load

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("a",type=int);p.add_argument("b",type=int)
    p.add_argument("elf");p.add_argument("ram")
    a=p.parse_args(); programs=(a.a,a.b)
    if set(programs)!={627,827}:
        p.error("require #627 wet and #827 in either order")
    try:
        evidence=subprocess.check_output([sys.executable,"-B",CHECK,ROOT/"layout/target-layout.bin",
            a.elf,a.ram,"--programs",str(a.a),str(a.b),"--roots","48","52","55","59","62","65"],text=True)
        print(json.dumps(verify(json.loads(evidence),programs),sort_keys=True))
    except (ValueError,KeyError,subprocess.CalledProcessError) as e:
        p.exit(2,f"wet pair load: {e}\n")

if __name__=="__main__":main()
