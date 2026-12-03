"""Sustained held-stress receipt for explicit, observable scope."""
import argparse, hashlib, importlib.util, json, os, subprocess, sys
from pathlib import Path
ROOT=Path("/tmp/dnperf")
HERE=Path(__file__).resolve().parent
CHECK=HERE.parent/"pair-656-627/check_pair.py"

def require(ok,msg):
    if not ok: raise ValueError(msg)

def number(r,k,m=0):
    v=r.get(k);require(type(v) is int and v>=m,f"invalid {k}");return v

def digest(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def tape(phase):
    require(phase in (0,5),"only pinned 0/+5 ms phase")
    roots=(48,52,55,59,62,65)
    return dict(keys=f"{3550+phase}:SEQ PLAY,{3600+phase}:SEQ PLAY^",
                midi=";".join(f"{4400+phase+3*i}:9{ch}{note:02x}58"
                         for i,note in enumerate(roots) for ch in (1,2)))

def validate_result(w,m,ms):
    require(ms==24000,"not sustained test")
    number(w,"dma_scored_halves",1950)
    bad=number(w,"dma_failed_edge_count")
    require(bad<=w["dma_scored_halves"] and w.get("dma_refill_verified") is (bad==0),"contradictory DMA")
    require(number(w,"witness_clock_hz")==2880000000 and number(w,"witness_end_tick")>=ms*2880000,"truncated timing")
    peak=number(m,"peak_us",1)
    clean=bad==number(m,"firmware_xruns")==number(m,"guard_activations")==0
    return dict(scope="24s-native-held-stress-only",release_certified=False,held_timing_pass=clean and peak<=10809,
        coverage=dict(held_lane_settings="verified-from-native-terminal-state",
            sustained_cadence="verified-from-raw-DMA",
            active_wet_returns_per_window="unverified",
            simultaneous_audio_contributions_per_window="unverified",
            authored_arp_or_seq="not-exercised",release_retrigger="not-exercised",
            controlled_ui_usb_pressure="not-exercised",full_pcm_parity="unverified"))

def module(path):
    spec=importlib.util.spec_from_file_location(Path(path).stem,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("model",choices=("elite","pro"))
    p.add_argument("a",type=int); p.add_argument("b",type=int)
    for k in ("elf","runner","project","seed_nor","run"):
        p.add_argument(k,type=Path)
    p.add_argument("--phase",type=int,default=5)
    a=p.parse_args()
    try:
        ms=24000
        scope=tape(a.phase)
        case=f"p{a.a}-{a.b}-directpair-long-phase{a.phase}"
        raw={k:a.run/f for k,f in (("pcm","dac.s16le"),("dma","dma.jsonl"),("ram","ram.bin"))}
        e=json.loads(subprocess.check_output([sys.executable,"-B",CHECK,str(a.a),str(a.b),a.elf,
              raw["ram"],a.project,a.seed_nor],text=True))
        syms={}
        for line in subprocess.check_output([os.environ["DNBOX_NM"],"-S",a.elf],text=True).splitlines():
            col=line.split()
            if len(col)==4:syms[col[3]]=int(col[0],16),int(col[1],16)
        import struct
        ram=raw["ram"].read_bytes()
        def rd(name,n):
            address,size=syms[name]; off=address-0x01c00000
            require(size>=4*n and 0<=off<=len(ram)-4*n,f"invalid symbol {name}")
            return struct.unpack_from(f"<{n}I",ram,off)
        dbg=rd("x0x_dbg",13)
        require(dbg[0]==0x44424731 and dbg[1]>0,"missing native metrics")
        m=dict(peak_us=dbg[2],guard_activations=rd("eng_guard_count",1)[0],firmware_xruns=rd("audio_xruns",1)[0])
        witness=ROOT/"matrix-next-156/strict_witness.py"
        scorer=ROOT/"src/docs/engineering-delivery/synth-one-realtime-handoff/fixture/dma_score.py"
        w=json.loads(subprocess.check_output([sys.executable,"-B",witness,raw["dma"],raw["pcm"],
             hex(syms["abuf"][0]),str(ms),"--scorer",scorer],text=True))
        require(w.get("raw_pcm_sha256")==digest(raw["pcm"]) and w.get("raw_dma_sha256")==digest(raw["dma"]),
            "strict witness/PCM changed")
        result=validate_result(w,m,ms)
        setup=dict(model=a.model,programs=[a.a,a.b],phase_ms=a.phase,duration_ms=ms,
                   fixture=dict(project_object_sha256=digest(a.project),seed_nor_sha256=digest(a.seed_nor),expected_tape=scope),
                   tools={k:digest(v) for k,v in dict(elf=a.elf,runner=a.runner,strict_geometry=witness,dma_scorer=scorer,load_checker=CHECK).items()})
        result.update(case=case,setup=setup,load=e,timing=m,dma=w,ram_sha256=digest(raw["ram"]))
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as ex:
        p.exit(2,f"held stress evidence invalid: {ex}\n")
    print(json.dumps(result,allow_nan=False,sort_keys=True))
if __name__=="__main__":main()
