# Admit stable held attacks on #627 without skipping an envelope edge

The bank matrix identifies #627 Solitude as the worst single-Synth-One
case exercised. On Pro with onsetsplit, the passive trace shows the first
guard at 4431.200 ms (11,220 us, 96% instantaneous, 56.33% rolling).
Independent DMA edge 404 at 5371.617 ms is missing half the destination;
edge 405 has zero covered bytes and reports an active-bank write.
These are two different events, not a rolling-load trigger.

A separate CPU profile at 5305–5370 ms, ending before the first failed
DMA edge and starting well after notes, attributes 5.01% of core-0 time
to the generic envelope slow path (not recoverable wall time).
The native layout compiler and RAM snapshot show both envelopes of all
six voices still in attack (mode 1) and none using the folded recurrence.
Both stages are sufficiently far from the transition at this point.

Test the earlier certified attack-drive option on top of the exact
onsetsplit candidate. It caches the same per-sample drive only when the
span cannot cross the original attack edge or the decay sustain is
bit-stable. Edge-near and unstable cases use the original runtime code.
Use the existing profile and fixture scripts, `attack-drive.patch` and
`solitude-attack-flags.txt`; stage only p627-chi with the existing bank.
The host digest runner compares onsetsplit with solitudeattack (copy the
prior check.c alongside host-run.sh). All 906 PCM/state digests and 13
directed edit cases agree. 14,820 bank and 1,903 directed spans admitted
a genuine attack while the original completed-transition counts did
not change. On the native profile snapshot all six #627 voices now
take the exact folded attack path. The separate envelope leaf drops
out of the top 24 functions on both cores. Do not use these PC shares
as independent DMA timing evidence.

| #627, 8.5 s, phase 0 | Elite | Pro |
| --- | ---: | ---: |
| Onsetsplit peak | 11.739 ms | 11.742 ms |
| Attack-drive peak | 11.704 ms | 11.696 ms |
| Firmware XRUNs | 6 → 1 | 6 → 1 |
| Failed independent DMA edges (671 each) | 12 → 2 | 11 → 2 |
| Guard activations | 1 → 1 | 1 → 1 |

The first guard moved to 4546.861 ms (Elite) and 4651.706 ms (Pro),
still instantaneous. Both images fit, with 908/916 B Elite/Pro XIP
free and the same 688 B pool margin. Both replay loads verify six
sounding voices, the preset's native Room and no insert Delay, both
kits, BREAK playback, and five installed BREAKs. No sound shortcut,
guard change, hardware writes, defaults, or release qualification.
The work remaining is the residual stalls and CPU guard on #627,
plus the broader dual-engine and authored-ARP blockers. This
experimental patch is not the binary used for the 91-run matrix.
