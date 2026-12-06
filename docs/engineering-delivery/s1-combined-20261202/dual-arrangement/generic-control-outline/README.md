# Attribute generic Synth One voice cost and isolate control updates

This is an isolated diagnostic on top of `wetjoined` from the preceding
sustained-voice-cost checkpoint, not a change to the default firmware.
The measured scene uses six held Synth One voices plus Chicago, both
drum kits, BREAKs, global delay and Synth One Delay/Room. The 906-entry
pack and five BREAKs are pinned. Guard, voice and tail settings are not
changed. The test target is at most 10,809 us plus zero independently
failed DMA edges, firmware XRUNs and overload-guard activations.

## Profile

The active, sustained Pro #900 capture used 5140–5425 ms, after the six
MIDI messages. In the generic function FM accounts for 3.15% of sampled
core-0 time, control ticks 2.53%, envelope 1.89%, sub oscillator 1.75%,
filter/output 1.75%, and noise 1.45%. Another 3.89% of core time is in
the same function but cannot be confidently assigned to a source stage.
It includes entry/setup PCs as well as insufficient DWARF locations;
it is not all recoverable overhead. Oscillator-pair cost is separately
counted at 11.29% of core 0.

A separate active #827 capture at 4435–4500 ms has a different balance:
generic filter/output is 2.81%, envelope 2.38%, FM 2.32%, and control
updates 1.75%. This is onset, not the sustained #900 workload. See
[the instrumentation limitation](profiler-note.md).

Run the profiler against the normal Pro ELF. Build the matching ELF
again with only `-gline-tables-only` appended to the s1c unit in
`direct-settings.json`, then use that ELF for line lookup. Linked
layout and app image sizes matched. The app binaries differ at only
four bytes, the embedded DNR3 build link ID (offsets 179791–179794
in one-based cmp notation). The voice code actually profiled is
therefore byte-identical to the line-table mapping. No TPROF in
witness runs.

## Optimizations under test

The control-tick arithmetic stays identical. A flag puts only the
generic control update in a separate SRAM-resident function. The
ordinary generic sample function shrinks from 2382 to 1384 bytes and
its stack locals from 36 to 24 bytes, while the new control routine
is 1028 bytes. Total native XIP spent is 32 B; the RAM pool margin
does not move. This tests lower register pressure, not a DSP
approximation. It leaves the prepared path unchanged.

## Reproduce

Build the exact `wetjoined` base following its README, then apply
`generic-control-outline.patch` and use `generic-outline-flags.txt`
for both model candidates. To run focused exact host comparisons,
copy `combined-oscillator/{run.sh,check.c}` into a temporary work area,
apply `small-step-oscillator/host-matrix-i.patch`, then
`host-run.patch`. Run the resulting `run.sh` with the wet baseline
and outlined source trees, pack and empty output-directory path.
It checks all 906 renders and the 13 directed live-edit preset runs
using the pinned reduced host build. These are bitwise digests, not a
claim that both native arrangements are bit-identical after guard.

Use the existing mixed scripts with patches as above. Construct
`p900-chi` and `p827-chi` with
`inputs/project-heavy 2 0 2 inputs/p<N>-chi.objects s1-906.pack 1 <N> 85`.
The observer must cover 0..8500 ms for first-guard attribution.
Make each witness output directory fresh. Use
`require-full-tail.py <config>-<model>-<case>` only when there is
one scored witness run for that case; it is expected to reject rows
that still rely on the guard.

## Matched initial results

| Six voices + Chicago, 8.5 s, phase 0 | Peak us, wet → outlined | First guard, wet → outlined |
| --- | ---: | ---: |
| #900 Elite | 10,661 → 10,643 | refill 427 → 427 |
| #900 Pro | 10,666 → 10,758 | refill 427 → 603 |
| #827 Elite | 11,556 → 11,541 | refill 322 → 322 |
| #827 Pro | 11,551 → 11,548 | refill 322 → 322 |

All eight runs scored 0 failed DMA edges out of 671 and 0 firmware
XRUNs, but all eight invoked guard. #827 missed the 10,809 us target on
both models and triggered the instantaneous guard. #900 triggered
the rolling guard; the Pro result extends the full tail by 2.042 s
versus this turn's paired Pro control, not versus a different build
from the previous checkpoint. This is not a qualifying result.

The Pro #900 PC profile shows why simply shortening the function
is not sufficient: the stock function takes 16.82% of core 0,
whereas the outlined hot function and new control routine sum to
16.84% (14.61 + 2.23). Work moved to the new function. It did not
materially reduce the combined sampled cost in this window. Do not
advance this as the general solution.
