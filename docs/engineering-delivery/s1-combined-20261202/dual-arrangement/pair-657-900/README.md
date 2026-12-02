# Measure #657 and #900 without #867, including the swapped lanes

Held-note arrangement, phase zero, 8.5 seconds, pinned 360 MHz emulator and
independent DMA witness. A and B each sounded six held notes verified in
native RAM (48, 52, 55, 59, 62, 65). Both retain their authored Delay and
Room; both kits trigger all 11 tracks, with BREAK playing and the same five
loops installed. ARP is off for these two *held* workloads; these are not
authored-ARP qualification. NOR is byte-identical after each run.

| A + B | Elite base → attack | Pro base → attack |
| --- | ---: | ---: |
| 657 Lost in Space + 900 Parallel Sitcoms | 13.587 → **13.572 ms** | 13.593 → **13.576 ms** |
| 900 Parallel Sitcoms + 657 Lost in Space | 14.224 → **13.997 ms** | 14.219 → **14.013 ms** |

All eight runs activated the guard. Each had 176 firmware XRUNs and
352 failed DMA edges of 669 independently scored refills. The attack
change helps some peaks, not the primary failure. The swap costs 0.425 ms
on Elite and 0.437 ms on Pro in the attack candidate; it changes no XRUN
verdict. The individual #657 and #900 controls next to Chicago cannot be
added to estimate this workload, because that arrangement changes the
worker map as well as the work.

## Which synth was last

Separate passive Pro replays with identical DMA JSONL and PCM to
unobserved runs map existing publications to the scheduled DMA edge.
On the attack candidate, all 353 complete long spans (128 or more
frames) in each order's 176 failing callbacks used peer mask 0x0A:
core 1 does 808 then B, core 0 does 909 then A. Across those spans B's
render publication followed A's mix publication in 294/353 and
313/353 respectively. Median gap was +0.142 and +0.219 ms. This is a
readiness difference, not measured idle time. The first miss (edge 320 on Pro,
both lane orders) has 256+256 frames and B publishes
about 0.39–0.47 ms after A mix in both lane orders.

The peak in both Pro orders is edge 546, 24+232+256. In the two long
spans, #657 is the later synth publication in **either** slot: when A,
#900 has already returned before the A mix publication; when B, #657
arrives 0.636/0.714 ms after the A mix. A perfect counterfactual that
removes every positive B-after-A-mix gap still leaves 175/176 failing
callbacks above the physical DMA period in *each* order. This bounds
a B-only handoff change, not every possible scheduling change. The
guard first fired around 4.424 seconds from instantaneous render
time, not average load. The long-run deficit needs DSP cuts, not
moving the release limit or removing effects.

## Shared exact square sub experiment

Both synth programs use square sub-oscillators. Applied only the
already checked `../voice-square-sub.patch` and
`-DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1` on top of the attack candidate. Pro
peaks improved **13.576 → 13.459 ms** and **14.013 → 13.909 ms**, but
both still recorded 176 firmware XRUNs, 352 failed DMA edges and one
guard activation. Native Pro audit: 916 B XIP free, 688 B pool margin,
50,440 B permanent and 84,736 B delay-backed code, no extra queue.
All 906 host PCM/state digests and 13 directed live-edit cases match
the attack-only reference. The guarded native runs are timing tests,
not a complete sound-parity claim.
No shipping change. Even the best case remains 2.650 ms above the
10.809 ms release target. Preserve full sound when targeting both
lanes' generic oscillator/filter work and #657's wet path.

## Reproduce

Use the candidate source recipes in [solitude-residual](../solitude-residual/)
and existing tools, with project arguments
`DNBOX_FIXTURE_PRESET_B=900 project-scan 2 2 2 OUT s1-906.pack 1 657 85`
and reversed presets. Use the non-mixed `witness.sh` (two MIDI channels),
then `check-load.py --programs A B --roots 48 52 55 59 62 65`.
For observation, export the symbol words from `guard-words.py` and
point `pair-callback.py` at the passive run. Baseline and candidate
native evidence is in the two witness receipts. No distribution,
device writes or changes to defaults.
