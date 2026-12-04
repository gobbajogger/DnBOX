#!/usr/bin/env python3
"""Independently score a previously admitted SRAM bench capture."""
import argparse, hashlib, json, struct
from pathlib import Path

from dma_score import score_dma_trace
from strict_sram_gate import RAM_BASE, addresses, check_run

def score(p):
    live=check_run(p,"voice_run_generic")
    saved=json.loads((p/"sram-admission.json").read_text())
    if saved!=live:
        raise ValueError("stale or mismatched SRAM admission")
    sym=addresses(p/"symbols")
    pcm=(p/"pcm.raw").read_bytes()
    ram=(p/"ram").read_bytes()
    if not pcm or len(pcm)%2048:
        raise ValueError("missing or partial DAC capture")
    u32=lambda k,off=0:struct.unpack_from("<I",ram,sym[k]-RAM_BASE+off)[0]
    if u32("x0x_dbg")!=0x44424731:
        raise ValueError("firmware diagnostics did not initialize")
    dma=score_dma_trace(p/"dma.jsonl",sym["abuf"],len(pcm)//2048,include_failed_edges=True)
    peak,xrun,guard=u32("x0x_dbg",8),u32("audio_xruns"),u32("eng_guard_count")
    return dict(admission=live, peak_us=peak,xruns=xrun,load_guard=guard,
                dma=dma,release_gate=peak<=10809 and xrun==0 and guard==0 and dma["dma_refill_verified"],
                pcm_sha256=hashlib.sha256(pcm).hexdigest(),
                delay_lease_at_end=u32("fm1_delay_code_delta"),
                inputs=(p/"inputs.sha").read_text().splitlines())

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    a=p.parse_args()
    print(json.dumps(score(a.run),indent=2))
