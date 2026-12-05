"""Line-table attribution of generic voice PCs (only for the exact profiled ELF)."""
import argparse, os, re, subprocess
from collections import Counter

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('elf')
p.add_argument('profile')
a = p.parse_args()
symbols = {}
for row in subprocess.check_output([os.environ['DNBOX_NM'], '-nS', a.elf], text=True).splitlines():
    f = row.split()
    if len(f) in (3, 4):
        symbols[f[-1]] = (int(f[0], 16), int(f[1], 16) if len(f) == 4 else 0)
ram = symbols['_s1_hot_start'][0]
load = symbols['_s1_hot_load'][0]
end = ram + symbols['_delay_lease_load_end'][0] - load
entry, size = symbols['voice_run_generic']
cores = [Counter(), Counter()]
totals = Counter()

for row in open(a.profile):
    f = row.split()
    if len(f) < 3 or f[0] not in ('0','1'):
        continue
    c, pc, n = int(f[0]), int(f[1], 16), int(f[2])
    if ram <= pc < end:
        pc += load - ram
    if entry <= pc < entry + size:
        cores[c][pc] += n
    totals[c] += n

pcs = sorted(set(cores[0]) | set(cores[1]))
data = subprocess.check_output(['addr2line','-iaf','-e',a.elf], input=''.join(f'{pc:x}\n' for pc in pcs),
                               text=True, stderr=subprocess.DEVNULL)
rows = {}
pc = None
for line in data.splitlines():
    if line.startswith('0x'):
        pc = int(line,16)
        rows[pc] = []
    else:
        assert pc is not None
        rows[pc].append(line)

def label(frames):
    for i, fn in enumerate(frames[::2]):
        loc = frames[2*i+1]
        m = re.search(r'/s1c.c:(\d+)',loc)
        if fn != 'voice_run_kernel_mode' or not m:
            continue
        line = int(m[1])
        if 968 <= line <= 1027: return 'Envelope'
        if 1028 <= line <= 1042: return 'Control updates'
        if 1043 <= line <= 1068: return 'Oscillator dispatch (excludes osc_pair)'
        if 1069 <= line <= 1082: return 'Sub oscillator'
        if 1083 <= line <= 1114: return 'FM'
        if 1115 <= line <= 1133: return 'Noise'
        if 1134 <= line <= 1162: return 'Filter and output'
    return 'Other / unattributed generic'

for core, counts in enumerate(cores):
    if not counts:
        print(f"core {core}: no generic voice PCs in {totals[core]} samples")
        continue
    bins = Counter()
    for pc, n in counts.items():
        bins[label(rows[pc])] += n
    print(f'core {core}: {sum(counts.values())} generic / {totals[core]} total samples')
    for cat, n in bins.most_common():
        print(f'{100*n/totals[core]:5.2f}% of core  {100*n/sum(counts.values()):5.2f}% of generic  {cat}')
    groups = Counter()
    for pc,n in counts.items():
        frames=rows[pc]
        for fn,loc in zip(frames[::2],frames[1::2]):
            if fn == 'voice_update_controls':
                m=re.search(r'/s1c\.c:(\d+)',loc)
                if m:
                    ln=int(m[1])
                    if ln <= 802: area='Pitch and oscillator steps'
                    elif ln <= 820: area='FM/balance/resonance/key track'
                    elif ln <= 833: area='Filter modulation and clamp'
                    else: area='Filter coefficients'
                    groups[area] += n
                else:
                    groups['Other control PCs'] += n
                break
    for cat, n in groups.most_common():
        print(f'  control detail: {100*n/totals[core]:5.2f}% of core  {cat}')
    hotspots=Counter()
    for pc,n in counts.items():
        f=rows[pc]
        if f:
            hotspots[(f[0], f[1].split('/')[-1])] += n
    for (fn,line), n in hotspots.most_common(12):
        print(f'  {100*n/totals[core]:5.2f}%  {fn} {line}')
