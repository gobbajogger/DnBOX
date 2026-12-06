# Phase-resident oscillator leaf and the cache-miss bound

No production firmware change. No timing gate pass or measured full-arrangement
speedup from the leaf. These independent diagnostic tests narrow the next experiment.

A/B emulator on the already-scored grouped and slower recurrence images:
passive cache counts at 5,000–5,200 ms and the exact grouped e373 service
window (absolute ticks 14483883006–14520543153). Both observer replays matched
each corresponding unobserved PCM, DMA, final RAM and NOR byte for byte.
The strict observer does not use the alternate single-step TPROF schedule.

The recurrence image does not add cache-miss charge in the exact e373 time
window: C0/C1 go from 629/353 to 624/355. The entire observed grouped
charge on both cores sums to about 0.818 ms before concurrent overlap;
that includes any non-audio work and is well below the 1.917 ms Pro gap.
In the broader 200 ms window most C0 misses map to main input/control
code, so those totals cannot be used as a refill budget. This is not a
complete explanation for the slower recurrence; we leave it out.

Audio math route: keep two generic oscillator phases and invariant controls
local for seven samples, either interleaved or split into two narrower side
passes with a binary32 sample blend. This is not the earlier full generic
tile wrapper and is not the prepared-only NOKR path. Each host level
(-O0/-O2) matched 1,000,000 deterministic windows, 3,996,951 stereo
oscillator terms and complete voice states across three implementations.

A standalone Pi32 r3 test through the strict emulator, outside real-time
firmware, gave matching phase/output digests for both representative shapes.
The side-split leaf saves ~23–27.4 executed instructions per test frame
against the scalar leaf; the larger two-phase-local version saves ~24.5
per frame. The total includes matched fixture overhead, not full voice
rendering, noise, filter, FM or the kits. The two-side variant compiles to
878 B at O2 before the scalar fallback; the stand-alone scalar leaf is
728 B. The replacement difference is not integration cost or evidence
that 148 bytes of existing app flash are sufficient.

For native replay build the bare probe with the grouped flags and the
existing emulator probe CRT/linker script. Extract .text and prepend
0x120 zero bytes because the raw emulator maps it at 0x02000000; start at
0x02000120, stop at 3,000,000 steps, and capture all 12 probe_boundary
hits. Each consecutive start/end pair spans 256 seven-frame transactions.

Next: implement only a narrow, shared oscillator leaf before integrating
longer tiles. Require real no-control slot admission, exact oscillator,
envelope, noise RNG, filter and full FX order; fallback unchanged before
ARP/MIDI/automation/control edges. Look at whole-runtime code size after
replacing, not duplicating, the inline scalar fallback, and test held and
ARP-heavy full arrangements before claiming a win.
