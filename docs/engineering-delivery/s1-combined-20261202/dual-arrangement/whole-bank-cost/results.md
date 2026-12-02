# Native heavy-load comparison

All 91 planned single-Synth-One board/preset runs completed and
verified the intended load: 37 presets on both Elite and Pro, plus
17 more Pro-first selection-sensitivity cases (54 distinct presets).
All 906 were measured across the two Linux host builds; those times
only prioritize the native cases. See [exact row data](single-results.csv),
[sample and voice proof](single-load.jsonl), and [eligibility counts](comparison.txt).

The same candidate binary per model played each single-preset case
for 8.5 seconds, with Chicago, both kits, BREAK and unchanged factory
FX. 47/91 passed: 20/37 Elite and 27/54 Pro. 44 activated the CPU
guard. Only the two matched #627 rows missed independent DMA edges
in this single-Synth-One matrix; these are already included among
the guard failures. Zero missed refills by itself is not a pass.

| Preset | Elite peak | Pro peak | Single-preset outcome |
| --- | ---: | ---: | --- |
| 627 Solitude | 11.739 ms | 11.742 ms | Guard; 12/671 and 11/671 missed edges |
| 657 Lost in Space | 11.429 ms | 11.425 ms | Guard, no missed edges |
| 893 Swarv | 11.393 ms | 11.396 ms | Guard, no missed edges |
| 368 AM Pad | 11.382 ms | 11.389 ms | Guard, no missed edges |
| 349 Solina Strings Bright | 11.275 ms | 11.290 ms | Guard, no missed edges |
| 863 Sunday Strings | 11.221 ms | 11.235 ms | Guard, no missed edges |
| 827 Mellostar | 10.817 ms | 10.806 ms | Guard, no missed edges |
| 900 Parallel Sitcoms | 10.636 ms | 10.693 ms | Pass on both in this held-note case |

## Check the hardest single preset against the previous build

The earlier wetjoined ELF makes the same #627 arrangement slightly
slower at the peak, 11.805/11.800 ms Elite/Pro, but records fewer
missed edges: 9/10 rather than 12/11. Both builds activate guard on
both boards. The shared-leaf candidate cannot be called better for
#627 on the strength of its 66/58 us lower worst-block time.
All four load checks verified six active held notes, both kits,
BREAK and factory Room on; the preset has no insert Delay.

[Two-Synth-One results](multilane.md) are separate. All eight failed
the release criteria and produced real missed DMA edges. The worst
peak was 14.329 ms in authored #900 + #900 on Pro, with 332/668
missed edges. The direct 867 + 657 and 867 + 827 cases reached
351/669 missed edges per board. Those workloads, and #627, take
priority over obtaining the last few microseconds for #827 alone.
No release, default changes or keyboard writes.
