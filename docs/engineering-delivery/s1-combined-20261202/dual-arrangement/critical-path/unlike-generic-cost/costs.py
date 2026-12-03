#!/usr/bin/env python3
"""Audit existing passive Pi32 op counts, without running the guest."""
import argparse
import bisect
from collections import Counter, defaultdict
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

GENERIC = 'voice_run_generic'
# Reviewed bands in d8room's Pi32 r3 listing only; branches interleave code.
# Do not apply to another ELF or charge ambiguous blocks by nearest address.
PIN = '487fb39392aa2c7286f4d153ab3eac79c49dfdd5197fef578f5063ba7f570d8e'
WINDOW = (14477849046, 14514597558, 17559)
LISTING_PIN = 'c2499774f3df7bb902eae315c2fa0a0fd2bfacb20c0b4fa35b12cd8b984ffc41'
OPLOG_PIN = '0523b843ea1d57edb29b9b98aedaf7982e0741d13109e4462222a226b422d78c'
LEAVES = {
    'envelope': ('voice_generic_env_slow',),
    'osc_morph': ('shape_morph', 'shape_kind0_correction'),
    'control_tick': ('lfo01_code','lfo10_code','s1u_ladder_a','fm_log2f','fm_exp2f','fm_tanf','fm_cosf'),
    'fm_phase': ('fm_floorf',),
    'noise': ('lfo10_code',),
    'filter_mix': ('s1u_hp2',),
}
BANDS = (
    (0x20070c6, 0x200710e, 'dispatch_frame'),
    (0x200710e, 0x200727a, 'osc_morph'),
    (0x200727a, 0x200728e, 'fm_phase'),
    (0x200728e, 0x20072a8, 'dispatch_frame'),
    (0x20072a8, 0x20072fc, 'envelope'),
    (0x20072fc, 0x200730e, 'control_tick'),
    (0x200730e, 0x20073d4, 'osc_morph'),
    (0x20073d4, 0x20076d8, 'control_tick'),
    (0x20076d8, 0x2007754, 'osc_morph'),
    (0x2007754, 0x2007804, 'control_tick'),
    (0x2007804, 0x200788c,'osc_morph'),
    (0x200788c, 0x2007892, 'control_tick'),
    (0x2007892, 0x2007a5c, 'osc_morph'),
    (0x2007a5c, 0x2007aaa, 'control_tick'),
    (0x2007aaa, 0x2007b04, 'osc_morph'),
    (0x2007b04, 0x2007b74, 'sub'),
    (0x2007b74, 0x2007c54, 'fm_phase'),
    (0x2007c54, 0x2007ca6, 'noise'),
    (0x2007ca6, 0x2007dca, 'filter_mix'),
    (0x2007dca, 0x2007df0, 'dispatch_frame'),
)
# Addresses where the decoded base register is proved from a preceding sp+offset.
# 7318 loads frame alias stored at 70fa after 70f4 computed sp+60.
STACK_ALIAS = {0x200731c: 'stack_store'}
SP = re.compile(r'\[\s*(?:--\s*)?sp(?=\s|\+|\-|\])')
INSTR = re.compile(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+(\S.*?)\s*$')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode_listing(lines):
    result = {}
    for ln in lines:
        m = INSTR.match(ln)
        if m:
            pc = int(m[1], 16)
            if pc in result and result[pc] != m[2]:
                raise ValueError(f'ambiguous decode {pc:x}')
            result[pc] = m[2]
    return result


def memkind(pc, op):
    if pc in STACK_ALIAS:
        return STACK_ALIAS[pc]
    # Calls are not spill events. Write-back or push/pop is counted separately.
    if not SP.search(op):
        return ('direct_voice' if re.search(r'\[r12(?:[+\]-])', op)
                else 'indirect_or_nonmem')
    if '{' in op or re.search(r'\bpc\b', op):
        return 'abi_frame'
    sides = re.split(r'(?<![!<>=])=(?!=)', op, maxsplit=1)
    if len(sides) != 2:
        return 'unknown_stack'
    # Read-modify-write represented as one operation, charged once.
    if re.search(r'[+*|&^/-]\s*$', sides[0]) and SP.search(sides[0]):
        return 'stack_rmw'
    if SP.search(sides[0]):
        return 'stack_store'
    return 'stack_load'


def read_ops(lines, window):
    rows = {}
    header = None
    for ln in lines:
        if ln.startswith('dnbox-op-window,'):
            if header is not None:
                raise ValueError('duplicate window')
            header = tuple(map(int, ln.strip().split(',')[1:]))
        if ln.startswith('dnbox-op-cost,'):
            _, core, pc, n, cost = ln.strip().split(',')
            c, p, n, cost = int(core), int(pc, 16), int(n), int(cost)
            if c not in (0, 1) or (c, p) in rows or n <= 0 or cost < n:
                raise ValueError('bad or duplicate op row')
            rows[c, p] = (n, cost)
    if header != window or len(rows) != window[2]:
        raise ValueError('op window/header/count mismatch')
    return rows


def summary(rows, ins, lo, hi, hot_load, hot_end, hot_start):
    costs, counts = defaultdict(Counter), defaultdict(Counter)
    for (core, pc), (n, t) in rows.items():
        if hot_start <= pc < hot_start + hot_end - hot_load:
            pc += hot_load - hot_start
        if not lo <= pc < hi:
            continue
        stage = next((s for l, h, s in BANDS if l <= pc < h), 'ambiguous')
        kind = memkind(pc, ins[pc]) if pc in ins else 'unmapped_decode'
        for k in ((stage, kind), (stage, 'all'), ('generic_total', kind), ('generic_total', 'all')):
            costs[core][k] += t
            counts[core][k] += n
    return [
        {f'{a}/{b}': dict(instructions=counts[c][a,b], eighth_cycles=t, model_us=round(t/2880, 4))
         for (a,b),t in sorted(costs[c].items())}
        for c in (0,1)
    ]


def symbols(elf):
    listing = subprocess.check_output(['readelf', '-sW', elf], text=True)
    found = {}
    for line in listing.splitlines():
        row = line.split()
        if len(row) == 8 and re.fullmatch(r'\d+:', row[0]) and row[6] != 'UND':
            found[row[-1]] = int(row[1], 16), int(row[2], 0), row[3]
    return found


def leaf_upper_bounds(rows, syms, load, end, hot):
    # Direct helper body charges only, not their callees. This whole-window
    # bound may include drum, FX, and other callers. Never add across stages.
    names = set(n for group in LEAVES.values() for n in group)
    sections = sorted((a, a+n, name) for name, (a,n,k) in syms.items()
                      if name in names and k == 'FUNC' and n)
    starts = [a for a,_,_ in sections]
    results = [Counter(), Counter()]
    for (core,pc), (_,t) in rows.items():
        if hot <= pc < hot + end - load:
            pc += load - hot
        i = bisect.bisect_right(starts, pc)-1
        if i >= 0 and pc < sections[i][1]:
            results[core][sections[i][2]] += t
    return [{name: round(t/2880, 4) for name,t in sorted(d.items())} for d in results]


def audit(root):
    elf = root/'d8room/build/nightly-direct-pro/smk37/x0x.elf'
    assert sha(elf) == PIN
    fixture = root/'d8room-pro-p657-900-directpair'
    clean, obs = fixture/'witness-0-8500', fixture/'modern-cost-0-8500'
    digests = {name: sha(obs/name) for name in ('dac.s16le','dma.jsonl','ram.bin','flash.bin')}
    assert all(sha(clean/name) == h for name,h in digests.items())
    s = symbols(elf)
    load, end, hot = (s[n][0] for n in ('_s1_hot_load','_s1_hot_load_end','_s1_hot_start'))
    delta, = struct.unpack_from('<I', (obs/'ram.bin').read_bytes(), s['s1_hot_delta'][0]-0x1c00000)
    lease, = struct.unpack_from('<I', (obs/'ram.bin').read_bytes(), s['fm1_delay_code_delta'][0]-0x1c00000)
    assert (load + delta) & 0xffffffff == hot and lease == 0
    lo, size, _ = s[GENERIC]
    asm = root/'modern-op-cost/d8room-voice-current.dis'
    log = obs/'run.log'
    assert sha(asm) == LISTING_PIN and sha(log) == OPLOG_PIN
    with log.open() as f:
        rows = read_ops(f, WINDOW)
    with asm.open() as f:
        report = summary(rows, decode_listing(f), lo, lo+size, load, end, hot)
    published = json.loads((root/'modern-op-cost/pro-p657-900-directpair.json').read_text())
    assert all(report[c]['generic_total/all'] == published['functions'][c][GENERIC] for c in (0,1))
    return dict(case='Pro unlike #657+#900 e373; older d8room image',
                elf_sha=PIN, listing_sha=sha(asm), oplog_sha=sha(obs/'run.log'),
                parity_to_ordinary_bad_capture=digests,
                exclusive_generic=report,
                direct_helper_body_ceiling_model_us=leaf_upper_bounds(rows,s,load,end,hot),
                helper_by_stage_nonadditive=LEAVES,
                nonexclusive_note='No caller-tagged data. Helper bounds are whole-window direct-body only; exact stage inclusives unavailable.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/tmp/dnperf'))
    print(json.dumps(audit(parser.parse_args().root), indent=2))
