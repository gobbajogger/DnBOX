"""Profile one partial DMA refill, verifying an exact uninstrumented trace prefix."""
import argparse
from bisect import bisect_right
from collections import Counter
import gzip
import json
import lzma
import os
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
    args=p.parse_args()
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
    require(args.edge in verified["active_failed_edges"] and 0<edge["covered_bytes"]<4096
            and prev["covered_bytes"]==4096,"Select a partial refill after a complete one")
    lo,hi=prev["observed_tick"],edge["observed_tick"]
    shot=hi//2880000+2500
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
            q=subprocess.run([runner,"--fwsc",package,"--flash",d/"flash.bin","--mhz","360",
                              "--shot",str(shot),"--usb","--lcd-only"], cwd=d,env=env,
                             pass_fds=(fd,pcm,ram),capture_output=True,check=True)
            test=[json.loads(l) for l in Path(f"/proc/self/fd/{fd}").read_bytes().splitlines()]
        finally:
            for handle in (fd,pcm,ram): os.close(handle)
        require(b"flash: 0 erases / programs" in q.stdout and (d/"flash.bin").read_bytes()==flash,
                "Profile modified virtual NOR")
    mismatch=next(((i,a.get("event"),a.get("seq"),
                    [k for k in a if a[k]!=b.get(k)]) for i,(a,b) in enumerate(zip(test[:-1],original))
                   if a!=b),None)
    require(test[-1]["event"]=="dma_end" and test[-1]["tick"]>=shot*2880000
            and test[:-1]==original[:len(test)-1] and test[-2]["seq"]>args.edge,
            f"Profile changed replay prefix or lost deadline {args.edge}: mismatch={mismatch}, "
            f"last_edge={test[-2].get('seq')}, footer_tick={test[-1].get('tick')}, shot={shot}")
    stderr=q.stderr.decode("ascii").splitlines()
    require(stderr and stderr[0].startswith(f"dnbox-pc-count-window,{lo},{hi},"),"Unverified PC window")
    counts=[]
    for line in stderr[1:]:
        marker,cpu,pc,n=line.split(",")
        require(marker=="dnbox-pc-count" and cpu in ("0","1"),"Unexpected profile output")
        counts.append((int(cpu),int(pc,16),int(n)))
    require(len(counts)==int(stderr[0].split(",")[-1]) and
            len(counts)==len({(core,pc) for core,pc,_ in counts}),"Incomplete PC records")
    lines=subprocess.check_output([os.environ["DNBOX_NM"],"-nS",elf],text=True).splitlines()
    regions=sorted((int(f[0],16),int(f[1],16),f[3]) for line in lines
                   if len(f:=line.split())==4 and f[2] in ("t","T","w","W") and int(f[1],16)>0)
    # The ELF's native symbols already use execution addresses for XIP and SRAM.
    starts=[a for a,_,_ in regions]
    totals={0:Counter(),1:Counter()}
    for core,pc,n in counts:
        i=bisect_right(starts,pc)-1
        name=regions[i][2] if i>=0 and pc<regions[i][0]+regions[i][1] else "<unmapped>"
        totals[core][name]+=n
    print(json.dumps(dict(edge=args.edge,coverage=edge["covered_bytes"],nominal_deadline=edge["scheduled_tick"],
                          observed_window=[lo,hi],verified_prefix_edges=test[-2]["seq"],
                          core_instructions={c:sum(t.values()) for c,t in totals.items()},
                          top_symbols={c:t.most_common(16) for c,t in totals.items()},
                          scope="whole DMA bank lease; modeled PC counts, not DSP cycles or callback attribution"),
                     indent=2))

if __name__=="__main__":
    try: main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
