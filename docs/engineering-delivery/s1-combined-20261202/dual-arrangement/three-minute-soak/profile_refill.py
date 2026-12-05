"""Profile one partial DMA refill, verifying an exact uninstrumented trace prefix."""
import argparse
from bisect import bisect_right
from collections import Counter
import gzip
import json
import lzma
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from stressbench import ELF_SHA, PACKAGE_SHA, require, sha

RUNNER_SHA="4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path)
    p.add_argument("edge",type=int)
    p.add_argument("--clean",action="store_true",help="Require a clean refill after another clean refill")
    p.add_argument("--handoff",action="store_true",help="Trace matched tag33 mailbox and engine stores")
    p.add_argument("--charge-from",type=Path,help="Use exact callback window from the verified handoff")
    p.add_argument("--observer",type=Path,help="Pinned compressed passive instruction-charge observer")
    args=p.parse_args()
    require(bool(args.charge_from)==bool(args.observer),"Supply both charge reference and observer")
    require(not (args.charge_from and args.handoff),"Run stage snapshots and charge separately")
    root=Path(os.environ["R"])
    stage=Path(os.environ["STRESS_STAGE"])
    elf=Path(os.environ["STRESS_ELF"])
    runner=root/"emu/target/release/fm1-live"
    package=stage/"run.fwsc"
    require(sha(elf.read_bytes())==ELF_SHA and sha(package.read_bytes())==PACKAGE_SHA
            and sha(runner.read_bytes())==RUNNER_SHA,"Unpinned input")
    verified=json.loads((args.capture/"stress-report.json").read_text())
    source=gzip.decompress((args.capture/"dma.jsonl.gz").read_bytes())
    require(verified["valid_capture"] and sha(source)==verified["dma_sha"],"Unverified reference")
    original=[json.loads(l) for l in source.splitlines()]
    edge_rows={e["seq"]:e for e in original if e["event"]=="dma_edge"}
    prev,edge=edge_rows[args.edge-1],edge_rows[args.edge]
    failed=set(verified["active_failed_edges"])
    require(prev["seq"] not in failed and prev["covered_bytes"]==4096,
            "Previous refill must be clean and complete")
    if args.clean:
        require(args.edge not in failed and edge["covered_bytes"]==4096,
                "Selected clean refill was not complete")
    else:
        require(args.edge in failed and 0<edge["covered_bytes"]<4096,
                "Select a partial refill after a complete one")
    lo,hi=prev["observed_tick"],edge["observed_tick"]
    callback=None
    if args.charge_from:
        report=json.loads(args.charge_from.read_text())
        require(report["verified_prefix_edges"]>=args.edge+2,"Incomplete callback reference")
        rows=report["mailbox_and_stage"]
        boundary=next(r for r in rows if r["edge"]==args.edge)
        require(boundary["tick"]==hi,"Reference deadline differs")
        callback=boundary["render_half"]-(not boundary["in_audio"])
        lo=next(r["tick"] for r in rows if r["store"]=="1c7c0e8" and r["in_audio"]
                and r["render_half"]==callback)
        hi=next(r["tick"] for r in rows if r["store"]=="1c7c0e8" and not r["in_audio"]
                and r["render_half"]==callback+1 and r["tick"]>lo)
    shot=hi//2880000+150
    require(shot<verified["window_ms"][1],"No room for a prefix profile at capture end")
    tape=(args.capture/"input.txt").read_text().strip()
    require(sha((tape+"\n").encode())==verified["tape_sha"],"Reference tape mismatch")
    flash=lzma.decompress((stage/"flash.bin.xz").read_bytes())
    require(sha(flash)==verified["nor_sha"],"Reference project mismatch")
    with tempfile.TemporaryDirectory(prefix="dnbox-profile-",dir="/tmp") as tmp:
        d=Path(tmp); (d/"work").mkdir()
        (d/"flash.bin").write_bytes(flash)
        fd=os.memfd_create("dnbox-profile-dma")
        pcm=os.memfd_create("dnbox-profile-pcm")
        ram=os.memfd_create("dnbox-profile-ram")
        try:
            trace=d/"dma-stream"
            env=dict(os.environ, LD_PRELOAD=str(Path(__file__).with_name("trace_fd.so")),
                     DNBOX_PRIVATE_TRACE_PATH=str(trace),DNBOX_PRIVATE_TRACE_FD=str(fd),
                     FM1_DNBOX_DMA_TRACE=str(trace),FM1_DNBOX_ABUF=f'{original[0]["abuf_address"]:x}',
                     FM1_DNBOX_PCM=f"/proc/self/fd/{pcm}",FM1_DUMPRAM=f"/proc/self/fd/{ram}",
                     FM1_DNBOX_PC_COUNTS=f"{lo}:{hi}",FM1_STRICT="1",FM1_NO_SKIP="1",
                     FM1_BENCH_KEYS="3550:SEQ PLAY,3600:SEQ PLAY^",FM1_USB_SEND=tape)
            if args.handoff:
                # Addresses checked against the exact pinned ELF/disassembly.
                env["FM1_DNBOX_STAGE_WORDS"]="1c3b300:4,1c3b344:4,1c3b308:4,1c3b8f4:4,1c3b8f0:4,1c3b8dc:4,1c3b5f2:1,1c3b6f8:4,1c3b87c:4,1c7c0dc:4,1c7c0e8:4,1c7c0ec:4,1c7c0f8:4,1c3b5f4:1,1c3b5f1:1,1c3b8d8:4"
            command=[runner]
            observer_fd=None
            if args.charge_from:
                image=lzma.decompress(args.observer.read_bytes())
                require(sha(image)=="aa70b57fe76fd9f2a854ae6e0b3dd775f1df254ad5570987a5bc615c7a0b4588",
                        "Unpinned charged observer")
                observer_fd=os.memfd_create("dnbox-charge-observer")
                with os.fdopen(os.dup(observer_fd),"wb") as target: target.write(image)
                os.fchmod(observer_fd,0o500)
                env.pop("FM1_DNBOX_PC_COUNTS",None)
                env["FM1_DNBOX_OP_COST"]=f"{lo}:{hi}"
                command=[f"/proc/self/fd/{observer_fd}"]
            try:
                q=subprocess.run([*command,"--fwsc",package,"--flash",d/"flash.bin","--mhz","360",
                              "--shot",str(shot),"--usb","--lcd-only"], cwd=d,env=env,
                             pass_fds=(fd,pcm,ram)+(() if observer_fd is None else (observer_fd,)),
                             capture_output=True,check=True)
            finally:
                if observer_fd is not None: os.close(observer_fd)
            test=[json.loads(l) for l in Path(f"/proc/self/fd/{fd}").read_bytes().splitlines()]
        finally:
            for handle in (fd,pcm,ram): os.close(handle)
        require(b"flash: 0 erases / programs" in q.stdout and (d/"flash.bin").read_bytes()==flash,
                "Profile modified virtual NOR")
    # The runner can change slice size near the shorter run's stop point.
    # Require the full prefix through two flips after the selected deadline,
    # leaving a 100+ ms runway before the stop. Do not compare shutdown.
    end_index=args.edge+4  # header + epoch + edges through edge+2
    measured=test[:end_index]
    mismatch=next(((i,a.get("event"),a.get("seq"),
                    [k for k in a if a[k]!=b.get(k)]) for i,(a,b) in enumerate(zip(measured,original))
                   if a!=b),None)
    require(test[-1]["event"]=="dma_end" and test[-1]["tick"]>=shot*2880000
            and len(measured)==end_index and measured[-1].get("seq")==args.edge+2
            and measured==original[:end_index],
            f"Profile changed replay prefix or lost deadline {args.edge}: mismatch={mismatch}, "
            f"last_edge={test[-2].get('seq')}, footer_tick={test[-1].get('tick')}, shot={shot}")
    cutoff=measured[-1]["observed_tick"]//2880000
    def dispatch(console):
        return [(int(t),m) for t,m in re.findall(r"^\[\s*(\d+) ms\] usb out: (.+)$",console,re.M)
                if int(t)<=cutoff]
    require(dispatch(q.stdout.decode())==dispatch((args.capture/"console.log").read_text()),
            "Profile MIDI dispatch drifted before the verified deadline")
    stderr=q.stderr.decode("ascii").splitlines()
    other_stderr=[]
    handoff=None
    if args.handoff:
        stage_rows=[]
        pc_rows=[]
        low=edge_rows[args.edge-3]["observed_tick"]
        high=edge_rows[args.edge+2]["observed_tick"]
        for line in stderr:
            m=re.fullmatch(r"dnbox-stage (\d+) ([0-9a-f]+) (\d+) (\[.*\])",line)
            if not m:
                if line.startswith(("dnbox-pc-count,","dnbox-pc-count-window,")):
                    pc_rows.append(line)
                else:
                    # Preserve any non-stage output for inspection. Replay
                    # validity still depends on exact DMA and MIDI prefix.
                    other_stderr.append(line)
                continue
            tick,addr,ordinal,raw=m.groups()
            tick,ordinal=int(tick),int(ordinal)
            if low<=tick<=high:
                words=json.loads(raw)
                require(len(words)==16,"Invalid stage observation")
                stage_rows.append(dict(tick=tick,store=addr,edge=ordinal,job=words[0],
                   done=words[1],function=f"{words[2]:08x}",stage=words[3],packed_arg=words[4],
                   fx_done=words[5],waited=words[6],xrun=words[7],guard=words[8],
                   render_half=words[9],in_audio=words[10],firmware_late=words[11],
                   last_render_us=words[12],worker_mask=words[13],worker_next=words[14],fx_frames=words[15]))
        expected=list(range(args.edge-3,args.edge+3))
        require([r["edge"] for r in stage_rows if r["edge"]]==expected,
                "Handoff did not cover all six DMA boundaries")
        require(all(a["tick"]<=b["tick"] for a,b in zip(stage_rows,stage_rows[1:])),
                "Nonmonotonic handoff stage records")
        handoff=stage_rows
        stderr=pc_rows
    header, rowtag=("dnbox-op-window","dnbox-op-cost") if args.charge_from else (
        "dnbox-pc-count-window","dnbox-pc-count")
    require(stderr and stderr[0].startswith(f"{header},{lo},{hi},"),"Unverified instruction window")
    counts=[]
    for line in stderr[1:]:
        marker,cpu,pc,n,*charge=line.split(",")
        require(marker==rowtag and cpu in ("0","1") and len(charge)==bool(args.charge_from),
                "Unexpected profile output")
        counts.append((int(cpu),int(pc,16),int(n),int(charge[0]) if charge else 0))
    require(len(counts)==int(stderr[0].split(",")[-1]) and
            len(counts)==len({(core,pc) for core,pc,_,_ in counts}),"Incomplete PC records")
    lines=subprocess.check_output([os.environ["DNBOX_NM"],"-nS",elf],text=True).splitlines()
    symbols={f[-1]:int(f[0],16) for line in lines if len(f:=line.split()) in (3,4)}
    regions={}
    for line in lines:
        f=line.split()
        if len(f)!=4 or f[2] not in ("t","T","w","W"): continue
        pc,size=int(f[0],16),int(f[1],16)
        if size and 0x02000000<=pc<0x020fa500 and size>regions.get(pc,(0,None))[0]:
            regions[pc]=(size,f[3])
    starts=sorted(regions)
    hot,limit,load,load_end,lease_end=(symbols[k] for k in (
        "_s1_hot_start","_s1_hot_limit","_s1_hot_load","_s1_hot_load_end","_delay_lease_load_end"))
    def resolve(pc):
        if hot<=pc<limit: pc=pc-hot+load
        elif limit<=pc<limit+lease_end-load_end: pc=pc-limit+load_end
        if 0x02087000<=pc<0x02097000: return "<BLE controller>"
        i=bisect_right(starts,pc)-1
        if i>=0:
            addr=starts[i]
            size,name=regions[addr]
            if pc<addr+size: return name
        return "<unmapped>"
    totals={0:Counter(),1:Counter()}
    unmapped={0:Counter(),1:Counter()}
    charges={0:Counter(),1:Counter()}
    for core,pc,n,charge in counts:
        name=resolve(pc)
        totals[core][name]+=n
        charges[core][name]+=charge
        if name=="<unmapped>": unmapped[core][f"0x{pc:08x}"]+=n
    evidence={}
    if args.charge_from:
        evidence=dict(callback=callback, charged_base_ticks_by_symbol=charges,
                    all_instructions_by_symbol=totals, unit="2.88 GHz emulator ticks; no stalls or idle")
    print(json.dumps(dict(edge=args.edge,coverage=edge["covered_bytes"],nominal_deadline=edge["scheduled_tick"],
                          **evidence,
                          observed_window=[lo,hi],verified_prefix_edges=measured[-1]["seq"],
                          core_instructions={c:sum(t.values()) for c,t in totals.items()},
                          top_symbols={c:t.most_common(16) for c,t in totals.items()},
                          unmapped_pc_examples={c:t.most_common(4) for c,t in unmapped.items()},
                          mailbox_and_stage=handoff,observer_other_stderr=other_stderr,
                          scope="whole DMA bank lease; modeled PC counts, not DSP cycles or callback attribution"),
                     indent=2))

if __name__=="__main__":
    try: main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
