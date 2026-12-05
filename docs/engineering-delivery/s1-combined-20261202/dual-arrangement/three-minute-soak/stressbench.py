"""Independently qualify a captured one-minute firmware stress replay."""
import argparse
from bisect import bisect_right
import gzip
import hashlib
import json
import lzma
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LIMIT_US = 10809
ELF_SHA = "2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482"
PACKAGE_SHA = "cc53c30de33a7802c912310180da5a82596af51903d5d8965684fd6493bfb891"
RAM_BASE = 0x1C00000

def require(test, message):
    if not test:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verdict(peak, xruns, guard, failed):
    require(all(type(x) is int and x >= 0 for x in (peak, xruns, guard, failed))
            and peak > 0, "Invalid runtime counters")
    return [label for label, bad in [
        ("render_budget", peak > LIMIT_US), ("firmware_xrun", xruns > 0),
        ("guard", guard > 0), ("dma_refill", failed > 0)] if bad]

def prove_workload(region):
    """Native layout checked against the exact pinned Pro ELF in qualify()."""
    roots = [48, 52, 55, 59, 62, 65]
    arena = region("original_bass", 10688)
    lanes = []
    for i, program in enumerate((867, 900)):
        b = arena[i * 5344:(i + 1) * 5344]
        held = sorted(b[v + 100] for v in range(840, 840 + 6 * 184, 184)
                      if struct.unpack_from("<f", b, v + 96)[0] > 0 and b[v + 101])
        room_on, room_mix, delay_on, delay_mix = [
            struct.unpack_from("<f", b, 184 + 4 * field)[0] for field in (37, 40, 41, 44)]
        require(b[5340:5342] == b"\x02\x01" and b[3720] == 0
                and struct.unpack_from("<H", b, 3336)[0] + 1 == program
                and held == roots and room_on == delay_on == 1
                and all(math.isfinite(x) and 0 < x <= 1 for x in (room_mix, delay_mix))
                and struct.unpack_from("<i", b, 2840)[0] > 0, f"Synth lane {i + 1} load mismatch")
        lanes.append(dict(program=program, held_roots=held, room_mix=room_mix, delay_mix=delay_mix))
    hits = struct.unpack("<22I", region("eng_hit_ms", 88))
    peaks = struct.unpack("<5H", region("eng_peak", 10))
    loops, = struct.unpack("<I", region("nloops", 4))
    require(all(hits) and all(peaks) and loops > 0, "Missing kits, synth audio or BREAK activity")
    return dict(lanes=lanes, triggered_kit_rows=[11,11], peaks_909_808_A_B_BREAK=peaks, break_loops=loops)

def qualify(path, elf, stage):
    root = Path(os.environ["R"])
    sys.path.insert(0, str(root/"src/docs/engineering-delivery/synth-one-realtime-handoff/fixture"))
    from dma_score import score_dma_trace
    require(sha(elf.read_bytes()) == ELF_SHA, "Unverified firmware ABI; this testbench is pinned to the Pro baseline")
    require(sha((stage/"run.fwsc").read_bytes()) == PACKAGE_SHA, "Unverified firmware package")
    symbols = {}
    for line in subprocess.check_output([os.environ["DNBOX_NM"], "-nS", elf], text=True).splitlines():
        p = line.split()
        if len(p) in (3,4):
            symbols[p[-1]] = (int(p[0],16), int(p[1],16) if len(p)==4 else None)
    plan = json.loads(subprocess.check_output([sys.executable,"-B",HERE/"run.py","--plan"]))
    start, stop = plan["window_ms"]
    result = json.loads((path/"result.json").read_text())
    require((result["mode"],result["shot_ms"],result["active_ms"]) ==
            ("performance-60",stop,60000), "Not a complete one-minute receipt")
    raw = gzip.decompress((path/"ram.bin.gz").read_bytes())
    trace = gzip.decompress((path/"dma.jsonl.gz").read_bytes())
    require(len(raw)==1048576 and sha(raw)==result["ram_sha"] and sha(trace)==result["dma_sha"],
            "RAM or DMA capture checksum mismatch")
    def region(name, size, exact=True):
        addr, count = symbols[name]
        off = addr-RAM_BASE
        require((count == size if exact else count >= size) and 0 <= off <= len(raw)-count,
                "Invalid native symbol layout: "+name)
        return raw[off:off+size]
    debug = region("x0x_dbg",12,False)
    require(debug[:4]==b"1GBD", "Missing native timing telemetry")
    peak, = struct.unpack_from("<I",debug,8)
    xruns, = struct.unpack("<I",region("audio_xruns",4))
    guard, = struct.unpack("<I",region("eng_guard_count",4))
    require((peak,xruns,guard)==tuple(result[k] for k in ("peak_us","xrun","guard")),
            "Firmware counter mismatch")
    require(region("perf_ctl",4,False).hex()==result["terminal_bend_damper"]=="337f4d00",
            "Terminal bend/damper mismatch")
    work = prove_workload(region)
    def span(first,last):
        lo,hi=symbols[first][0],symbols[last][0]
        require(RAM_BASE<=lo<hi<=RAM_BASE+len(raw),"Invalid memory span")
        return raw[lo-RAM_BASE:hi-RAM_BASE]
    def touched(first,last,marker):
        data=span(first,last)
        words=list(struct.iter_unpack("<I",data))
        first_used=next((i*4 for i,(w,) in enumerate(words) if w!=marker),len(data))
        count=sum(w==marker for w, in words)
        require(count>0 and first_used<len(data),"Missing stack watermark")
        return dict(reserved_bytes=len(data), written_extent_lower_bound_bytes=len(data)-first_used)
    memory=dict(pool_static_bytes=len(span("_pool_start","_pool_end")),
                c0_irq=touched("_sstack_lo","_sstack_top",0x49525153),
                c1_user=touched("_c1_ustack","_c1_ustack_top",0x43314D4B))
    memory["pool_margin_above_reserve_bytes"]=132864-memory["pool_static_bytes"]-8192

    console = (path/"console.log").read_text()
    match = re.findall(r"^\[\s*(\d+) ms\] usb out: +([0-9A-Fa-f ]+)$",console,re.M)
    tape = ";".join(f"{t}:{msg}" for t,msg in plan["events"])+"\n"
    require(tape==(path/"input.txt").read_text() and
            [bytes.fromhex(m).hex() for _,m in match]==[m for _,m in plan["events"]]
            and result["midi_events"]==len(match)==256,"MIDI workload mismatch")
    require("SMK-37 Pro" in console and f"at {stop} ms;" in console
            and "skipped 0 cycles" in console and "flash: 0 erases / programs" in console
            and re.search(r"audio peak over the last 0\.5 s: [1-9]\d*",console)
            and not (path/"stderr.log").read_bytes(),"Missing strict execution or audible output evidence")
    require(sha(lzma.decompress((stage/"flash.bin.xz").read_bytes()))==result["nor_sha"],
            "Project/virtual flash hash mismatch")
    class DMABytes:
        def read_bytes(self): return trace
    fresh = score_dma_trace(DMABytes(),symbols["abuf"][0],result["dma"]["dma_traced_halves"],
                            include_failed_edges=True)
    failed = set(fresh.pop("failed_edges"))
    require(fresh==result["dma"], "Independent DMA recount disagrees")
    header, arm, *edges, footer = map(json.loads, trace.splitlines())
    hz, period, origin = header["hz"], 33423360, arm["tick"]
    require(arm["event"]=="dma_epoch" and arm["reason"]=="arm" and not arm["trace_gap"]
            and not arm["prior_active_write"] and hz==2880000000 and footer["tick"]>=stop*hz//1000 and
            len(edges)==(footer["tick"]-origin)//period and
            footer["next_scheduled_tick"]==origin+(len(edges)+1)*period and
            all(e["scheduled_tick"]==origin+i*period for i,e in enumerate(edges,1)),
            "Incomplete deadline sequence")
    selected = [e for e in edges if start*hz//1000<=e["scheduled_tick"]<stop*hz//1000]
    active_failed = [e["seq"] for e in selected if e["seq"] in failed]
    bins = []
    for i, low in enumerate(plan["bin_starts_ms"],1):
        block=[e for e in selected if low*hz//1000<=e["scheduled_tick"]<(low+15000)*hz//1000]
        bins.append(dict(phase=i,scored=len(block),bad=sum(e["seq"] in failed for e in block),start_ms=low))
    require(len(selected)==5170 and bins==result["phase_bins"],"Incomplete measured windows")
    # Use time of the last logged dispatch, not acknowledgement or DSP application.
    times = [int(t) for t,_ in match]
    require(times==sorted(times),"Out-of-order dispatch timestamps")
    near = {k:dict(scored=0,missed=0) for k in ("within_25ms_of_dispatch","other")}
    for e in selected:
        ms = e["scheduled_tick"]*1000/hz
        j = bisect_right(times,ms)-1
        k = "within_25ms_of_dispatch" if j>=0 and ms-times[j]<=25 else "other"
        near[k]["scored"] += 1
        near[k]["missed"] += int(e["seq"] in failed)
    # Export an early, middle and late failed/pass pair for aligned source-PC profiling.
    by_seq = {e["seq"]:e for e in selected}
    examples = []
    for mark in (start+1000, start+30000, stop-1000):
        pair = {}
        for label, bad in (("failed",True),("clean",False)):
            choices = (e for seq,e in by_seq.items() if (seq in failed)==bad)
            edge = min(choices,key=lambda e:abs(e["scheduled_tick"]-mark*hz//1000),default=None)
            if edge:
                pair[label]=dict(seq=edge["seq"],deadline_tick=edge["scheduled_tick"])
        examples.append(pair)
    deadline_sha=sha(json.dumps([(e["seq"],e["scheduled_tick"],e["active_half"])
                                  for e in selected],separators=(",",":")).encode())
    reasons=verdict(peak,xruns,guard,len(failed))
    return dict(schema=1,board="Pro",valid_capture=True,passed=not reasons,failures=reasons,
                elf_sha=ELF_SHA,nor_sha=result["nor_sha"],tape_sha=sha(tape.encode()),
                fwsc_sha=sha((stage/"run.fwsc").read_bytes()),window_ms=[start,stop],
                pcm_sha=result["pcm_sha"],ram_sha=result["ram_sha"],dma_sha=result["dma_sha"],
                peak_us=peak,xrun=xruns,guard=guard,dma=fresh,active_dma_scored=len(selected),
                active_dma_failed=len(active_failed),active_failed_edges=active_failed,
                bins=bins,dispatch_proximity=near,terminal_workload=work,memory=memory,
                deadline_sha=deadline_sha,profiling_examples=examples,
                scope="MIDI dispatch and terminal controls, not continuous DSP attribution")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture",type=Path)
    try:
        args=parser.parse_args()
        report=qualify(args.capture,Path(os.environ["STRESS_ELF"]),Path(os.environ["STRESS_STAGE"]))
    except (ValueError, KeyError, TypeError, OSError, EOFError, struct.error,
            subprocess.CalledProcessError) as err:
        print(json.dumps(dict(valid_capture=False,error=str(err))),file=sys.stderr)
        return 2
    print(json.dumps(report,indent=2))
    return 0 if report["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
