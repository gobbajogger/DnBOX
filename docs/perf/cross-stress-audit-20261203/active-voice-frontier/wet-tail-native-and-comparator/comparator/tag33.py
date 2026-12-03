"""Adapter for tag33 logical observer; DO NOT reuse its addresses on other ELFs."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from compare import SCHEMA, witness

ELF = "2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482"
SIG = ("seq","original_bass","d909","d808","fx","brk","mst")
FIFO = ("miw","mir","cqw","cqr")

def adapt(where, variant, include_fifo=False):
    receipt=json.loads((where/"score.json").read_text())
    if receipt["elf"] != ELF: raise ValueError("tag33 absolute addresses do not apply to this image")
    dma=witness(where/"run/dma.jsonl.gz" if (where/"run/dma.jsonl.gz").exists() else where/"run/dma.jsonl")
    if dma["trace_sha256"]!=receipt["dma_sha"]: raise ValueError("trace SHA doesn't match score")
    groups, hashes=defaultdict(list),defaultdict(list)
    with (where/"run/run.log").open() as stream:
        for ln in stream:
            if ln.startswith("dnbox-logic,"):
                _, t, pos,*state=ln.strip().split(",")
                if len(state)!=len(SIG): raise ValueError("wrong tag33 state hash field count")
                hashes[int(t),int(pos)].append(dict(zip(SIG,state)))
            if ln.startswith("dnbox-e410,"):
                _, t,core,spent,k,pc,v,*f=ln.strip().split(",")
                d={key:int(value) for key,value in (x.split("=") for x in f)}
                groups[d["h"]].append((int(t),int(core),k,int(pc,16),int(v),d))
    out=[]
    for cid, gg in groups.items():
        issues=[]
        def ismark(z, pc,k,v=None): return z[2:4]==(k,pc) and (v is None or z[4]==v)
        opens=[z[0] for z in gg if ismark(z,0x206a940,"p")]
        closes=[z[0] for z in gg if ismark(z,0x1c7c0dc,"w")]
        cyc=[]
        for z in gg:
            if ismark(z,0x1c3b8f4,"w",0): cyc.append([])
            if cyc: cyc[-1].append(z)
        if not cyc and not opens and not closes: continue
        if len(opens)>1: issues.append("ambiguous_multiple_open_markers")
        if len(closes)>1: issues.append("ambiguous_multiple_close_markers")
        spans=[]
        for win in cyc:
            tick,_,_,_,_,d=win[0]
            key=(tick,d["d8"])
            h=hashes.pop(key,[])
            if len(h)>1: issues.append("ambiguous_multiple_signature_markers")
            def single(seq,key):
                if len(seq)>1: issues.append("ambiguous_multiple_"+key+"_markers")
                return seq[0] if len(seq)==1 else None
            spans.append(dict(cursor=d["d8"],frames=(d["j"]&255) or 256,stage0_tick=tick,
                 stage4_tick=single([z[0] for z in win if ismark(z,0x1c3b8f4,"w",4)],"stage4"),
                 mask=single([z[4] for z in win if ismark(z,0x1c3b5f4,"w")],"mask"),
                 signatures=h[0] if len(h)==1 else None,
                 fifo={k:d[k] for k in FIFO} if include_fifo else None))
        out.append(dict(id=f"h{cid}",spans=spans, open_tick=opens[0] if len(opens)==1 else None,
                        close_tick=closes[0] if len(closes)==1 else None,
                        emit_ticks=[z[0] for z in gg if ismark(z,0x200cad8,"p")],issues=issues))
    for t,pos in hashes:
        out.append(dict(id=f"orphan-signature-{t}-{pos}",spans=[],open_tick=None,close_tick=None,
                        emit_ticks=[],issues=["orphan_signature_no_stage0"]))
    return dict(schema=SCHEMA,workload=f'Pro:{receipt["input"]}:{receipt["project_regions"]}',
                cursor_domain="d8_frame/44100Hz",image=f"{ELF}/{variant}",callback_frames=512,
                expected_emits=2,capture_scope="selected logical windows",dma_sha256=dma["trace_sha256"],
                signature_scheme="tag33/stage0-word-fnv1a64-seven-fixed-ranges/v2",callbacks=out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run",type=Path); p.add_argument("variant")
    p.add_argument("--fifo-counters",action="store_true")
    x=p.parse_args()
    print(json.dumps(adapt(x.run,x.variant,x.fifo_counters),indent=2))
