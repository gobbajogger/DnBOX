# 909 tom upper-partial fusion: parity passed, native timing not qualified

The matched Pro #867/#900 one-minute replay points to transient work before the wet handoff. This experiment targets the two upper 909 tom shells only. It shares the rounded pitch recurrence while keeping their amp/phase state independent and retaining the order of the two rounded mix stores. It does not change note boundaries, sample rate, wave shape, FX, or voices. This is an experimental patch, not applied to production.

- Exact Pro comparison ELF: `2c05d9eeee8788c4635182b7fa840e52ba7a93e3a801a3913d1482e68a524482`. Exact 909 source SHA-256: `dab2cd0fa309d40bbac1879f234220dac99477fcf90683b062a739e95e275f75`.
- Host: 3,702,784 samples across 270,336 tiles, including all lengths 1–16 and sequences with 12+244 and 188+68 frame splits; compare each float in the mix, both pitch floats, and the complete three-shell partial state after every tile. Baseline without the tested helper fails to compile. Negative control changing the second upper phase ratio to 2.70 fails at the first seeded tile. Only the extracted helpers are certified here, not full linked playback.
- Native: compiler Pi32 r3, `-mfprev1 -Oz -fno-jump-tables -ffp-contract=off`, same diagnostic flags. Baseline disassembly for upper partial and parent sweep exactly matches the retained Pro build object. Counts below are assembly instruction rows, counting the second operation in a paired instruction separately, not cycles or measured playback.

| Shape | Upper-loop rows per sample | Stack references per sample | Upper helper plus sweep symbol bytes |
|---|---:|---:|---:|
| Original two passes | 68 | 0 | 564 |
| Fused, indexed | 71 | 6 | 684 |
| Fused, countdown | 70 | 5 | 680 |
| Fused, final amp writes split out | 67 | 7 | 662 |
| Fused, sequence fence | 68 | 9 | 660 |

There is no clear loop win. One fewer call and one fewer mix round-trip do not eliminate either diode's work, and the fused forms cause native register spilling. No native image was linked or replayed, no speedup is claimed, and the zero-dropout gate is still open. Keep the archived baseline and do not add this patch to the candidate firmware. The small exact structural alternative is fusing the stick generator into the existing tile finish, with no-stick and envelope-boundary fallback unchanged. To target a larger gain, isolate the fixed-drive diode coordinate/interpolation across all sounding shells; any table/cache idea needs a worst-case space bound and full numerical parity. Reuse the unchanged one-minute tape and independent DMA scoring for a viable native candidate.

## Host recheck
Use a scratch copy of the exact source, apply `tom-upper-fusion.patch`, pass its absolute path as the quoted `D9_INPUT` include, and point `-I` at the matching source DSP and generated-header directories. Compile `test-tom-upper-fusion.c` with C11, `-O2 -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections -Wl,--gc-sections -lm` and define `X0X_HOST=1`, `DNBOX_DIAG_D9_FULL_MAC=1`, `DNBOX_DIAG_D9_TOM_TRIPLE=1`, `DNBOX_DIAG_D9_TOM_TRIPLE_TILE=1`, `DNBOX_DIAG_D9_TOM_PARTIAL_TILE=1`. The prototype does not replace the original upper function when building the parity reference.
