#!/usr/bin/env python3
"""Classify modeled instructions only where disassembly/source evidence supports it."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess


def line_category(stack):
    for fn, source in stack:
        if fn in {"morph_decoded", "osc_pair", "intedge_quiet"}:
            return "main_oscillator"
        if fn == "voice_update_controls":
            return "voice_control"
        if fn != "voice_run_kernel_mode":
            continue
        m = re.search(r"/s1c\.c:(\d+)", source)
        if not m:
            continue
        l = int(m[1])
        for a,b,label in [(974,988,"voice_control"),(989,1048,"envelopes"),
                          (1049,1068,"voice_control"),(1069,1087,"main_oscillator"),
                          (1090,1114,"sub_oscillator"), (1115,1147,"fm"),
                          (1150,1166,"noise"), (1167,1167,"amplitude_scaling"),
                          (1170,1199,"per_sample_filter")]:
            if a<=l<=b:
                return label
    return None


def classify(record, map_, timing_dir, debug_dir):
    if (record['elf_sha256'] != map_['elf_sha256']
        or record['scope_entry'] != map_['scope_entry']):
        raise ValueError('map not pinned to replay')
    elf = timing_dir/'x0x.elf'
    de = debug_dir/'x0x.elf'
    if hashlib.sha256(elf.read_bytes()).hexdigest()!=record['elf_sha256']:
        raise ValueError('timing ELF changed')
    op = {int(addr,16): value['ticks'] for addr,value in record['op_charge_by_pc'].items()}
    def elf_sections(e):
        out=subprocess.check_output(['readelf','-W','-S',e],text=True)
        return {m[1]:(int(m[2],16),int(m[3],16),int(m[4],16)) for m in
                re.finditer(r'\[\s*\d+\]\s+(\S+)\s+\S+\s+([\da-f]+)\s+([\da-f]+)\s+([\da-f]+)',out)}
    sections=[elf_sections(e) for e in (elf,de)]
    raw=[e.read_bytes() for e in (elf,de)]
    mapped=set()
    for name in ('.text','.ram_text','.c1_text','.data'):
        ((a,i,n),(b,j,m))=(sec[name] for sec in sections)
        if a!=b or n!=m:
            raise ValueError(f'{name} moved/resized')
        changed={a+k for k,(x,y) in enumerate(zip(raw[0][i:i+n],raw[1][j:j+n])) if x!=y}
        for pc in op:
            if a<=pc<a+n:
                if any(pc+k in changed for k in range(6)):
                    raise ValueError(f'line-map build changed instruction bytes at {pc:08x}')
                mapped.add(pc)
    # Unmatched sections are unassigned; no alternate-build labels are read for those PCs.
    spans=sorted((int(a,16),int(b,16),k) for a,b,k in map_['ranges'])
    if any(a>=b for a,b,k in spans) or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError('overlapping or empty hand-labeled range')
    # Out-of-line and conservative labels are preferred for explicitly audited spans.
    manual={"main_oscillator_inline":"main_oscillator","main_oscillator_shape_morph":"main_oscillator",
            "filter_coefficients_inline":"filter_coefficients","per_sample_filter_inline":"per_sample_filter",
            "fm_inline":"fm"}
    dat=subprocess.check_output(['addr2line','-a','-f','-i','-e',de],
        input=''.join(f'{pc:08x}\n' for pc in sorted(mapped)),text=True,stderr=subprocess.DEVNULL)
    data=re.split(r'^0x([\da-fA-F]+)\n',dat,flags=re.M)
    stacks={}
    for addr,rows in zip(data[1::2],data[2::2]):
        ls=rows.splitlines()
        stacks[int(addr,16)]=list(zip(ls[::2],ls[1::2]))
    lo,hi=map(lambda x:int(x,16),map_['generic_bounds'])
    cost=Counter()
    for pc,t in op.items():
        k=next((label for a,b,label in spans if a<=pc<b),None)
        if k and pc in mapped:
            label=manual.get(k,k)
        else:
            label=line_category(stacks.get(pc,[])) if lo<=pc<hi else None
        if label is None:
            label='unassigned_inline' if lo<=pc<hi else 'unassigned_leaf'
        cost[label]+=t
    return dict(replay_elf_sha256=record['elf_sha256'],
        debug_elf_sha256=hashlib.sha256(de.read_bytes()).hexdigest(),
        compared_pc_count=len(mapped), bins=[dict(name=k,ticks=v,modeled_us=round(v/2880,3)) for k,v in cost.most_common()])


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for k in ('receipt','pc_map','timing_dir','debug_dir'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    print(json.dumps(classify(json.loads(a.receipt.read_text()),json.loads(a.pc_map.read_text()),
                              a.timing_dir,a.debug_dir),indent=2))
