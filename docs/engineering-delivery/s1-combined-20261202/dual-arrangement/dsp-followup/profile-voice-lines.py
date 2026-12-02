"""Line-table attribution of generic voice PCs (only for the exact profiled ELF)."""
import argparse, os, re, subprocess
from collections import Counter

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('elf')
p.add_argument('profile')
p.add_argument('line_elf')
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
# Only apply to manually verified equal instruction layout (see README).
dbg = next(l.split() for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',a.line_elf],text=True).splitlines() if l.split()[-1:] == ['voice_run_generic'])
assert int(dbg[1],16)==size
shift = int(dbg[0],16)-entry
data = subprocess.check_output(['addr2line','-iaf','-e',a.line_elf], input=''.join(f'{pc+shift:x}\n' for pc in pcs),
                               text=True, stderr=subprocess.DEVNULL)
rows = {}
pc = None
for line in data.splitlines():
    if line.startswith('0x'):
        pc = int(line,16)-shift
        rows[pc] = []
    else:
        assert pc is not None
        rows[pc].append(line)

def label(frames):
    for i, fn in enumerate(frames[::2]):
        loc = frames[2*i+1]
        m = re.search(r'/s1c.c:(\d+)',loc)
        if fn not in ('voice_run_kernel_mode','voice_run_kr','voice_run_generic') or not m:
            continue
        line = int(m[1])
        if 1037 <= line <= 1122: return 'Envelope'
        if 1123 <= line <= 1137: return 'Control updates'
        if 1138 <= line <= 1163: return 'Oscillator dispatch (excludes osc_pair)'
        if 1164 <= line <= 1182: return 'Sub oscillator'
        if 1183 <= line <= 1210: return 'FM'
        if 1211 <= line <= 1228: return 'Noise'
        if 1229 <= line <= 1257: return 'Filter and output'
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
    hotspots=Counter()
    for pc,n in counts.items():
        f=rows[pc]
        if f:
            hotspots[(f[0], f[1].split('/')[-1])] += n
    for (fn,line), n in hotspots.most_common(12):
        print(f'  {100*n/totals[core]:5.2f}%  {fn} {line}')
