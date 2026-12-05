"""Native held-control adapters; strictly not release or whole-bank coverage."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(os.environ.get("DNPERF", "/tmp/dnperf")).resolve()
LAYOUT = ROOT / "layout/target-layout.bin"
FEATURES = ROOT / "src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/coverage/preset-features.csv"
CHECKER = FEATURES.parent.parent / "whole-bank-cost/check-scan.py"
VOICE_TABLES = tuple(CHECKER.parent/f"host-{mode}-median.csv" for mode in ("default","ftz"))

def h(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def files(model, cfg, stager):
    tag = "smk37-elite" if model == "elite" else "smk37"
    return dict(project_generator=ROOT/"inputs/project-scan", pack=ROOT/"s1-906.pack",
                published=ROOT/f"{model}-published.fwsc", layout=LAYOUT, features=FEATURES,
                checker=CHECKER, stager=stager, adapter=Path(__file__),
                voices_default=VOICE_TABLES[0], voices_ftz=VOICE_TABLES[1],
                fwsc=ROOT/cfg/f"build/nightly-direct-{model}/x0x-{tag}.fwsc")

def voice_expectations(tables):
    result = None
    for path in tables:
        current = {}
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                program, voices = int(row["program"]), int(row["held_voices"])
                if program in current or voices not in (1, 6):
                    raise ValueError("invalid host held-voice cohort")
                current[program] = voices
        if set(current) != set(range(1, 907)) or (result is not None and current != result):
            raise ValueError("missing or divergent host held-voice cohorts")
        result = current
    if result is None:
        raise ValueError("no host voice table")
    return result

def semantics(model, cfg, stager, program=827, lane="a"):
    # Every literal below is used by the actual adapter.
    if model not in ("pro", "elite") or Path(cfg).name != cfg or cfg in (".",".."):
        raise ValueError("invalid board/build selection")
    if type(program) is not int or not 1 <= program <= 906 or lane not in ("a","b"):
        raise ValueError("invalid held preset or lane")
    expected = voice_expectations(VOICE_TABLES)[program]
    roots = [48,52,55,59,62,65]
    channel = "91" if lane == "a" else "92"
    order = ["2","0"] if lane == "a" else ["0","2"]
    programs = [program,0] if lane == "a" else [0,program]
    case_id = f"p{program}-chi" if lane == "a" else f"pchi-{program}"
    return dict(case=case_id, model=model, cfg=cfg, preset_number=program, lane=lane,
                duration_ms=8500, phase_ms=0, min_halves=671, mhz=360,
                keys="3550:SEQ PLAY,3600:SEQ PLAY^",
                midi=";".join(f"{4400+3*i}:{channel}{key:02x}58" for i,key in enumerate(roots)),
                roots=roots, programs=programs, voices=expected,
                object_command=order+["2","1",str(program),"85"],
                inputs_sha256={k:h(v) for k,v in files(model,cfg,stager).items()})

def validated():
    spec = json.loads(Path(os.environ["DN_SCREEN_FIXTURE"]).read_text())
    case = json.loads(Path(os.environ["DN_SCREEN_CASE"]).read_text())
    stager = Path(os.environ["DNPERF_SINGLE_STAGER"]).resolve(strict=True)
    expected = semantics(case["model"], spec["cfg"], stager, spec["preset_number"], spec["lane"])
    if spec != expected or any(case[k] != expected[k] for k in
            ("case","model","duration_ms","phase_ms","min_halves")):
        raise ValueError("fixture does not match invoked held-control inputs")
    model, cfg = spec["model"], spec["cfg"]
    board = "smk37-elite" if model == "elite" else "smk37"
    elf = ROOT/cfg/f"build/nightly-direct-{model}"/board/"x0x.elf"
    if elf.resolve(strict=True) != Path(os.environ["DN_SCREEN_ELF"]).resolve(strict=True):
        raise ValueError("replay and stager are not using the pinned build's ELF")
    return spec, stager, elf

def invoke_stage(run, spec, stager):
    inputs = files(spec["model"], spec["cfg"], stager)
    obj = run/"project.objects"
    a,b,k,s,p,send = spec["object_command"]
    env = dict(os.environ)
    for key in ("DNBOX_FIXTURE_AUTHORED_ARP", "DNBOX_FIXTURE_PRESET_B"):
        env.pop(key, None)
    subprocess.run([inputs["project_generator"],a,b,k,obj,inputs["pack"],s,p,send],
                   env=env, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,stager,"stage",spec["cfg"],spec["model"],
                    "--project",obj,"--output-dir",run],env=dict(os.environ,DNPERF_STAGE_ROOT=str(ROOT)),check=True)
    (run/"object.sha256").write_text(h(obj)+"\n")

def symbols(nm, elf):
    result = {}
    for line in subprocess.check_output([nm,"-S",elf],text=True).splitlines():
        words=line.split()
        if len(words)==4:
            result[words[3]]=int(words[0],16), int(words[1],16)
    return result

def invoke_replay(run, spec, elf):
    nm = os.environ["DNBOX_NM"]
    syms = symbols(nm, elf)
    # Disable inherited observer/scheduler overrides: only these benchmark controls apply.
    env = {k:v for k,v in os.environ.items() if not k.startswith("FM1_")}
    env.update(FM1_STRICT="1",FM1_NO_SKIP="1",FM1_BENCH_KEYS=spec["keys"],
               FM1_USB_SEND=spec["midi"],FM1_DUMPRAM=str(run/"ram.bin"),
               FM1_DNBOX_PCM=str(run/"dac.s16le"),FM1_DNBOX_DMA_TRACE=str(run/"dma.jsonl"),
               FM1_DNBOX_ABUF=f'{syms["abuf"][0]:x}')
    (run/"work").mkdir()
    with (run/"run.log").open("w") as log:
        subprocess.run([os.environ["DN_SCREEN_RUNNER"],"--fwsc",run/"run.fwsc",
                        "--flash",run/"flash.bin","--mhz",str(spec["mhz"]),
                        "--shot",str(spec["duration_ms"]),"--usb","--lcd-only"],
                        cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    ram=(run/"ram.bin").read_bytes()
    def read(name, count):
        base,size=syms[name]; offset=base-0x01c00000
        if not (0<=offset<=len(ram)-count*4 and size>=count*4):
            raise ValueError(f"invalid RAM symbol: {name}")
        return struct.unpack_from(f"<{count}I",ram,offset)
    dbg=read("x0x_dbg",13)
    if dbg[0]!=0x44424731 or not dbg[1]:
        raise ValueError("missing native debug timing")
    load=json.loads(subprocess.check_output([sys.executable,CHECKER,LAYOUT,elf,run/"ram.bin",
        "--programs",*map(str,spec["programs"]),"--roots",*map(str,spec["roots"]),
        "--features",FEATURES,"--voices",str(spec["voices"])],text=True))
    load["project_object_sha256"]=(run/"object.sha256").read_text().strip()
    load["pre_replay_mode"]="held-control"
    (run/"load.json").write_text(json.dumps(load,sort_keys=True))
    (run/"metrics.json").write_text(json.dumps(dict(
        peak_us=dbg[2],guard_activations=read("eng_guard_count",1)[0],
        firmware_xruns=read("audio_xruns",1)[0]),sort_keys=True))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="op",required=True)
    p=sub.add_parser("pin")
    p.add_argument("model")
    p.add_argument("cfg")
    p.add_argument("stager",type=Path)
    p.add_argument("--program", type=int, default=827)
    p.add_argument("--lane", choices=("a","b"), default="a")
    for op in ("stage","replay"):
        sub.add_parser(op).add_argument("run",type=Path)
    opts=parser.parse_args()
    if opts.op=="pin":
        print(json.dumps(semantics(opts.model,opts.cfg,opts.stager.resolve(),opts.program,opts.lane),sort_keys=True))
        return
    spec,stager,elf=validated()
    if opts.op=="stage":
        invoke_stage(opts.run,spec,stager)
    else:
        invoke_replay(opts.run,spec,elf)

if __name__=="__main__":
    main()
