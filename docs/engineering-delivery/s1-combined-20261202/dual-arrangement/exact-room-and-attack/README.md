# Exact Room, held envelopes and tom trials

Each trial is isolated on the same [held-attack source stack](../solitude-attack/).
None of these are production defaults or an installable release.

## Retain exact Room LFO weight across short tiles

#900's authored Room LFO used the per-sample Room helper. This variant
captures the exact wet weight at the original call site, retaining LFO
clock and modulation, then runs the *same* Room operations in order on
16-frame tiles. The scope requires all the existing wet coefficients
fixed, non-overlapping output planes, private native Room state, and
HFR off (optional HFR shares the voice RNG). It does not defer playback
into the next callback. Room high-pass, compressor refresh, wet/mono
history and widening timing use absolute frame indices. The final
partial tile flushes within the call.

The regular 906-program PCM/state A/B matches. The directed harness
comes from the pinned `combined-oscillator/check.c`: it exercises 11
programs with live edits. Earlier follow-up text called this particular
run 13 programs; the actual fixture used here, and for the newer
square-sub and kind-0 pair checks, enumerates 11. The storage/FX boundary
test additionally varied Room LFO selectors 1–3, Room/HP/widen edits,
block lengths 1,7,8,9,15,16,17,24,232,255,256, and an overlapping output
view (original fallback). It compares full PCM, voice/LFO state, Room
HP/compressor/half-rate registers and the actual FX memory allocations.
The actual admitted count is in
`room-tile-edge.txt` and must exceed 1,000. The new native render local
frame is 900 vs 836 bytes, +64, and app XIP free on Pro is 692 B.

On Pro, the same #900 + Chicago phase-zero workload moves 10.671 →
**10.573 ms** with bit-identical DAC PCM, zero firmware XRUNs, zero guard
and zero independently missed edges. The dual run with #657 is still far
outside the gate: 13.576 → 13.567 ms, 352 → 351 failed edges and *unchanged*
176 firmware XRUNs, plus the guard. Swapping the lanes is 14.013 →
14.037 ms and 352 bad edges unchanged. Retain as an exact single-case
experiment; do not select it as an improvement for full qualification.

## Inline private 808 active tom recurrence

The failing late high tom starts with a 44-sample gate and remains
in skin decay in both later spans, so skipping skin or all strike
work is not valid. The following 256-frame span already selects the
zero-shaper path. The test inlines the existing per-sample recurrence
and marks the disjoint voice/scratch pointers restrict; no arithmetic
changes. At -O0 and -O2, 33,600 varied-length dual-route tom/conga spans
match all four buses and complete kit state. Native Solitude still
misses edge 621: 11.704/11.696 → **11.728/11.704 ms** Elite/Pro,
one XRUN, two failed edges and one guard activation per board.
Reject this isolated change.

## Admit late fixed attacks without changing their transition

At the #657 peak the filter envelopes are still attacking near 0.988.
The existing proof uses the full zero-to-one slope at every sample,
so it rejects that span while the actual slope is much smaller.
For a fixed target of one, the exact two-rounding update is monotone.
If the first step decreases, later steps do not reverse; otherwise the
exact unrounded increment is bounded by `(1-a)*(1-y_start)`. For
the admitted range both complements are exact. Use 2^-22 per-sample
headroom for rounded recurrence and the original 0.9899 acceptance
cutoff for the bounded sum. Outside that finite range and span length
the reference rule is untouched. This never changes the 0.99 edge,
filter coefficient, envelope state math or audio guard.

The extracted test rejects the observed #657 state before the change;
afterward 300,000 near-edge probes found 134,208 added safe admissions
and no crossing within any admitted span. All 906 PCM/state digests and
11 directed program runs remain exact on the host. Native timings are
reported separately; this does not qualify the firmware.

| Workload with tighter attack proof | Elite peak | Pro peak | Native verdict |
| --- | ---: | ---: | --- |
| #627 + Chicago, 8.5 s, phase zero | **11.401 ms** | **11.418 ms** | **0/671 bad edges and zero XRUNs on each**, one guard each |
| #657 A + #900 B, same full held arrangement | 13.463 ms | 13.478 ms | 176 XRUNs and 352/669 bad edges each |
| #900 A + #657 B, swapped | 13.472 ms | 13.469 ms | 176 XRUNs and 352/669 bad edges each |

Both #627 images reproduce identical candidate PCM across boards,
restore six held roots and the intended load, and make no NOR changes.
The previous #627 phase-zero runs each missed two DMA edges and recorded
one firmware XRUN. This turns them into zero-dropout runs, but the peak
still misses the release target by 592/609 µs and the CPU guard remains
active. The reverse dual pair improves 525/544 µs, which does not reduce
the count of bad edges. Keep the diagnostic candidate, not as a release.

The Room variant also preserved exact DAC audio on Elite; phase-zero
peak 10.621 → 10.562 ms and separate 24 s phase +5 peak 10.657 →
10.611 ms. Both had zero guard, XRUNs and failed edges.

A passive Pro rerun of #627 has byte-identical PCM and DMA witness to
the unobserved run. Edge 621 is still the worst (48+208+256), but now
all 4096 bytes arrived before reuse. The first guard is a *different*
callback, 10.808 ms at 4.430785 s, because the instantaneous guard can
fire below the nominal 10.809 ms engineering target. Its rolling load
was only 56.16%. Do not remove or relax the guard. Both native memory
layout audits retain the 688 B margin above the 8192 B reserve; XIP
free is 572/580 B Elite/Pro.

Recreate the held-attack stack using
`../solitude-residual/rebuild-candidate.sh`, then apply one patch at a
time. Local attack uses `-DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1`;
Room uses `-DDNBOX_DIAG_S1_ROOM_LFO_TILE=1`; tom inline uses the same
flags. The host-only Room admission counter is compiled out on Pi32.
Use `bash room-tile-edge-run.sh BASE ROOM_CANDIDATE PACK OUTPUT`
with the existing host prerequisites. For tom, compile `tom-check.c`
against each tree's `drum808.c` and `x0x_param.c` with the held-attack
`DNBOX_DIAG_D8_` definitions, `-O0` and `-O2`,
`-fno-fast-math -ffp-contract=off`, and compare stdout SHA-256.
