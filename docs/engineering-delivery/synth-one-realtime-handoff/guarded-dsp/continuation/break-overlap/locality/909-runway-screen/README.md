# Closed lead: archived 909 near-unity path is never admitted

On the full d0 heavy scene with early BREAK, the Pro runs its 909 hats,
ride and crash through the **driven** sampler loop. The older near-unity
donor at ca711d0 only changes the undriven loop. In the unmodified fixture,
all four sampler voices read back drive 0.85 (activation threshold 0.25),
distortion type 0, and fractional rate 1.01097548: inc=1, incf=47,139,328.
The rate alone would look promising but is not the full admission predicate.

Counters sit outside the sample loop and do not select a new branch. The
diagnostic build was run at the stock 360 MHz with no skips, full authored
tails, six live Synth One ARP notes, wet Room and delay, 11 rows in each kit,
Chicago and BREAK. No device writes, fixture changes or audio renderer
substitution. Instrumentation changes code layout: use these counts, not
its peak timing or XRUN counts, to decide whether to port the donor.

| Native Pro, sampled voice frames | Active | Undriven | Donor-eligible |
|---|---:|---:|---:|
| Boot through 8 s | 346,747 | 0 | 0 |
| Settled 12–13 s | 68,644 | 0 | 0 |
| Boot through 24 s | 1,459,432 | 0 | 0 |

**Decision:** do not port the old undriven near-unity loop into this lane.
It cannot help any of these callbacks. The older four-frame 808 path and
the Chicago cold-unit size flags are already present in d0, and the current
split 808 cymbal code is not the old donor's source. Do not count any of
those as unclaimed timing gains.

The vendor island checker reported 527 direct targets inside 19,632 B of
the 20,352 B guarded extent for this instrumented build. The separate
dual-decoder audit cannot be run with the fallback emulator; it lacks
the `--describe` entry point. Use the pinned lab decoder before claiming
equivalent independent audit coverage. These are hardware-model replay
diagnostics, not hardware or independent DMA qualification.

## Reproduce

Start from d0 plus the early BREAK patch. Apply only counters.patch.
In the parent's Pro build/stage/replay procedure, use separate playback
outputs at 8,000, 12,000, 13,000 and 24,000 ms with offset 0 and the
full-tail diagnostic. Tell stage-break.py the selected build profile.
Preserve each shift0/ram.bin and report.json in ms-N for score.py,
which subtracts the two cumulative snapshots for the settled window.
The readers expect break-1/x0x.elf at that same staging root.

Compile rate-layout.c with the pinned Pi32 compiler, firmware/src/dsp and
build/gen include paths, and objcopy .rodata to rate-layout.bin. Then run
read-controls.py on the staging root. The checked ELF d909 symbol size
anchors the structure offsets rather than relying on host pointers.
