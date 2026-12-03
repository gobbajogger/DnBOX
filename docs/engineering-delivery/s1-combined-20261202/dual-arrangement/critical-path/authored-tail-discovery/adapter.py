"""Rolling runner stage/replay adapter; requires a pinned native observer driver."""
import argparse, json, os
from pathlib import Path
import struct, subprocess, sys
from observer import validate
from tape import build, sha

HERE=Path(__file__).resolve().parent
ROOT=Path("/tmp/dnperf")
REQUIRED=("tape","project","expectations","stage","observer")

def file_env(name):
    return Path(os.environ["DN_TAIL_"+name.upper()]).resolve(strict=True)

def profile_inputs(cfg, board):
    if Path(cfg).name!=cfg or cfg in (".","..") or board not in ("elite","pro"):
        raise ValueError("invalid profile board or path")
    tag="smk37" if board=="pro" else "smk37-elite"
    return dict(package=ROOT/cfg/f"build/nightly-direct-{board}"/f"x0x-{tag}.fwsc",
                model_seed=ROOT/f"{board}-published.fwsc",
                factory_bank=ROOT/"s1-906.pack")

def exact_inputs(fixture, pinned_case):
    files={name:file_env(name) for name in REQUIRED}
    # Bind own logic and bytes used to construct the scenario.
    files.update(adapter=Path(__file__), tape_builder=HERE/"tape.py", validator=HERE/"observer.py")
    files.update(profile_inputs(fixture["cfg"], pinned_case["model"]))
    if {name:sha(p) for name,p in files.items()} != fixture["inputs_sha256"]:
        raise ValueError("native adapter, observer or fixture inputs changed")
    spec=json.loads(files["tape"].read_text())
    if spec != build(spec["mode"],spec["phase_ms"],spec["duration_ms"],spec["model"],
                     spec["programs"],files["project"]):
        raise ValueError("tape not reproducible from actual project bytes")
    if any(spec[k]!=pinned_case[k] for k in ("model","duration_ms","phase_ms")) or fixture["case"]!=pinned_case["case"]:
        raise ValueError("fixture/model/cadence mismatch")
    if not os.access(files["observer"],os.X_OK):
        raise ValueError("native per-window observer driver is not executable")
    return spec,files

def input_pins(case,cfg):
    if Path(cfg).name!=cfg or cfg in (".",".."):
        raise ValueError("bad profile name")
    files={name:file_env(name) for name in REQUIRED}
    if not os.access(files["observer"],os.X_OK):
        raise ValueError("native per-window observer driver is not executable")
    files.update(adapter=Path(__file__), tape_builder=HERE/"tape.py", validator=HERE/"observer.py")
    files.update(profile_inputs(cfg,json.loads(files["tape"].read_text())["model"]))
    return {"case":case,"cfg":cfg,"inputs_sha256":{n:sha(f) for n,f in files.items()}}

def symbols(elf):
    result={}
    for line in subprocess.check_output([os.environ["DNBOX_NM"],"-S",elf],text=True).splitlines():
        f=line.split()
        if len(f)==4:
            result[f[3]]=int(f[0],16), int(f[1],16)
    return result

def native_metrics(ram, syms):
    def read(name,count):
        base,size=syms[name]; off=base-0x1c00000
        if not 0 <= off <= len(ram)-count*4 or size<count*4:
            raise ValueError(f"invalid native symbol {name}")
        return struct.unpack_from(f"<{count}I",ram,off)
    dbg=read("x0x_dbg",13)
    if dbg[0]!=0x44424731 or not dbg[1] or not dbg[2]:
        raise ValueError("missing native timing metrics")
    return dict(peak_us=dbg[2], guard_activations=read("eng_guard_count",1)[0],
                firmware_xruns=read("audio_xruns",1)[0])

def execute(op, run, spec, fixture, files):
    elf=Path(os.environ["DN_SCREEN_ELF"]).resolve(strict=True)
    model=spec["model"]; cfg=fixture["cfg"]
    tag="smk37" if model=="pro" else "smk37-elite"
    if elf!=(ROOT/cfg/f"build/nightly-direct-{model}"/tag/"x0x.elf").resolve(strict=True):
        raise ValueError("staged profile does not match pinned ELF")
    if op=="stage":
        subprocess.run([sys.executable,"-B",files["stage"],"stage",cfg,model,
                        "--project",files["project"],"--output-dir",run],
                       env=dict(os.environ,DNPERF_STAGE_ROOT=str(ROOT)),check=True)
        return
    syms=symbols(elf)
    env={k:v for k,v in os.environ.items() if not k.startswith("FM1_")}
    env.update(FM1_STRICT="1",FM1_NO_SKIP="1",FM1_BENCH_KEYS=spec["keys"],
        FM1_USB_SEND=spec["midi"],FM1_DUMPRAM=str(run/"ram.bin"),
        FM1_DNBOX_PCM=str(run/"dac.s16le"),FM1_DNBOX_DMA_TRACE=str(run/"dma.jsonl"),
        FM1_DNBOX_ABUF=f'{syms["abuf"][0]:x}')
    runner=os.environ["DN_SCREEN_RUNNER"]
    (run/"work").mkdir()
    with (run/"run.log").open("w") as log:
        subprocess.run([files["observer"],run,files["tape"],elf,runner,
                        "--fwsc",run/"run.fwsc","--flash",run/"flash.bin","--mhz","360",
                        "--shot",str(spec["duration_ms"]),"--usb","--lcd-only"],
                       cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    # A clean exit alone, RAM, or a summary alone is not enough.
    raw=run/"observer.jsonl"; obs=run/"observations.json"
    if not raw.is_file() or not raw.stat().st_size or not obs.is_file():
        raise ValueError("missing native per-window observer trace or summary")
    row=json.loads(obs.read_text())
    validate(spec,sha(files["tape"]),row,sha(raw),json.loads(files["expectations"].read_text()))
    metrics=native_metrics((run/"ram.bin").read_bytes(),syms)
    (run/"metrics.json").write_text(json.dumps(metrics,sort_keys=True))
    row.update(load_verified=True, observer_evidence_verified=True)
    (run/"load.json").write_text(json.dumps(row,sort_keys=True))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    pin=sub.add_parser("pin"); pin.add_argument("case"); pin.add_argument("cfg")
    for name in ("stage","replay"):
        sub.add_parser(name).add_argument("run",type=Path)
    a=p.parse_args()
    try:
        if a.op=="pin":
            print(json.dumps(input_pins(a.case,a.cfg),sort_keys=True))
        else:
            case=json.loads(Path(os.environ["DN_SCREEN_CASE"]).read_text())
            fixture=json.loads(Path(os.environ["DN_SCREEN_FIXTURE"]).read_text())
            spec,files=exact_inputs(fixture,case)
            execute(a.op,a.run,spec,fixture,files)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        p.exit(2,f"native {a.op}: {e}\n")
if __name__=="__main__": main()
