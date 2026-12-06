# Exact generic serial tiles: do not take the measured variants

The failure has a real broad-cost component. On all 176 late #867 +
#900 callbacks, there is zero fully retired peer time left to donate
before A completes; pretending the peer is reusable at B's prior
private return yields a largest possible window of 10.901 µs.
The existing lease is not legal on the busy mask-0x0a spans.

These experiments test the groundwork for a different approach:
stable generic polypatches can process 4–7 voice frames in one kernel
call, using a single native inner voice implementation for scalar and
tiled calls. Admit 3+ held roots, stable controls, certified envelope
state, no intervening control tick, no ownership split boundary and
no shared HFR RNG. Precompute per-frame LFO weight, retain official
LFO snapshots for wet processing, advance the voice-local noise
reference using the exact LCG skip, and sum original slots in order.
No effects, voices, guards, thresholds or audio buffering were cut.

Host: 906 bank runs plus 13 directed programs, including live edits
and warm prefixes from the exact prior native #657/#867/#900 captures.
All PCM/voice states/RNG/LFO digests match at O2 with contraction off.
The production tile path ran 360 tiles (2,397 frames), not a vacuous
fall-through. The separate low-level prefix proof admitted 27 tiles
(148 frames). Do not claim full instrument/firmware parity from this
host test alone.

Native Pro, phase-zero 8.5 s, exact six unarpeggiated held notes per
lane, original effects, both drum kits and 5 BREAK loops. A/B pairs
have byte-identical DAC captures, all NOR is unchanged, and the
layout audit decodes all relative branches:

| Profile | Presets | Control → tile peak |
|---|---|---:|
| S1C -Os, matched closure | #867 + #900 | 13.688 → 13.755 ms |
| S1C -O2, shared admission + XIP-only tile setup | #867 + #900 | 13.376 → 13.519 ms |
| S1C -O2, shared admission + XIP-only tile setup | #657 + #900 | 13.358 → 13.487 ms |

Every row still has guard=1, firmware XRUN=176, and 352/669
independently bad refills. Ordinary -O2 tile failed XIP by 184 B
and the RAMHOT/delay bounds. Shared admission alone still failed
RAMHOT; explicit absolute XIP setup made it fit with 36 B free
and 688 B of pool margin. -Os with relocation closure fits 1,528 B
free in the tiled build, but also slows its standalone control
versus the O2 baseline. Reject both variants as playback fixes.
Nothing changed in the shipping source or Nightly.

Reproduce from the same local-attack + square-sub stack. For
size-control and size-pair, apply the corresponding patch and
use size-settings.json as the direct diagnostic settings. For
compact-xip, apply its single patch and retain the original direct
settings. Add DNBOX_DIAG_S1_GENERIC_NOKR_TILE=1 only to candidates.
Extract both lanes of Pro #657↔#900 at the end of the 8.5 s
witness on the control plus #867+#900 at 5.2 s with snapshot.py
and pass the concatenated file to the host script in
DNBOX_TILE_FIXTURE; each command must use the exact matching
ELF/layout. Use the original replay helpers and readback proof.
The next useful experiment would remove per-frame oscillator or
filter work within an exact tile, not just repackage the same
kernel with additional live registers and indirect calls.
