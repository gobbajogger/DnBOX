# Phase residency: the full render, not just the fast leaf

The standalone phase leaf saved instructions, but the initial integrated
duplicate scalar fallback overflowed Pro app flash by 840 B and exceeded
the permanent copied-code/delay boundary. Do not move any boundaries.

In the two fitting experiments, the same leaf handles the single-frame
fallback instead of retaining an extra inline scalar copy. Phase tiles
are only considered for the generic, nonmono voice path, with no eligible
worker and bit-stable oscillator morph and level controls. The current
KR update has run before admission; each tile ends before the next KR
update and before the original backend call ends. Runtime owns the same
note/ARP boundaries. FM, sub, noise, filter, wet path, voices and mixing
still run per sample in the original order.

The million-window leaf tests are separate from the modelled admission
test. The latter matches 5,409,911 ordered terms at each host level,
including 2,746,883 prefetched. Both full-bank host and all 13 directed
live-edit byte streams match for both linked Pro candidates. There are
positive admissions in the normal bank test, and none in the directed
moving-control fixture; do not claim that glides use the tile.

Pro app flash goes from 148 to 372 B spare, and permanent copied code
goes from 51,200 to 50,976 B. Delay-backed code, pool margin and no audio
queue are unchanged. Passive strict PC counts for the seven-frame image
in 5.0–5.2 emulator seconds found 6,558 tile calls and 6,540 one-frame
fallback calls (calls, not frames), with identical PCM, DMA, RAM and NOR
to the unobserved image. C1's stack mark leaves 2,496 B (seven) or
2,468 B (eight) at the bottom in this exact scene, compared with 2,720 B
on the grouped baseline. The mark is not a proof for all workloads.

Same Pro phase-0 8.5 s full arrangement, #867 + #900, both synth lanes
six held notes, both Delay and Room, 11/11 rows on both kits, all BREAK
activity. Peak / firmware XRUNs / independent failed edges out of 669:

- Grouped baseline: 12.726 ms / 153 / 305.
- Shared seven-frame fallback: 13.545 ms / 176 / 352.
- Eight-frame variant: 13.248 ms / 173 / 346.

The eight-frame change reduces avoidable fallback at the KR boundary but
still regresses the full result relative to grouped. All have one guard
activation. None of these is a shipping or release-pass change. The larger
headroom is a size measurement, not a claim of playable improvement.
Reproduce with one patch and phase.flags applied to the exact grouped
source; use the same phase and independent DMA witness. No device or
virtual NOR writes were needed.

A third fitting variant keeps the eight-frame sound path but makes the
leaf read one side's controls through the owner and voice pointers,
avoiding the ten-argument scalar ABI. Full-bank and live-edit host audio
and state still match. Pro reaches **13.308 ms / 175 / 349** and one
guard activation. This last narrowing does not rescue performance; keep
all three variants opt-in and move to a different common-path cost.

## Additional heavy preset on the retained grouped build
Matched phase-0, 8.5-second **#827 + #827** on both Elite and Pro, six
held voices in each lane, factory Delay and Room, all kit rows and BREAK
activity: Elite **13.487 ms**, Pro **13.510 ms**, both **175 firmware
XRUNs**, **350/669 failed DMA edges** and one guard. Output streams are
identical between models but include the dropouts. This is a second
failing same-build workload, not evidence that twin preset settings alone
imply sharable state. Compare the live oscillator/DSP input state in the
actual failure windows before considering a duplicate-only path.
