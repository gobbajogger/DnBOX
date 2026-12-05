# Historical performance control: vendor/legacy V3-P0

V3-P0 is a **historical vendor/legacy control**, not the baseline for new
performance experiments. Retain the exact old artifacts and plain V3 separately
when reproducing archived results. For new work, establish a separate pinned baseline
per board and workload with the [required LLVM + native WL82 pair](../../../FIRMWARE-DEPENDENCIES.md).
Do not imply that changing the compiler and radio also preserves the old timing.

## Exact source and build

1. Reconstruct [plain V3](UNIFIED-V3-RECONSTRUCT.patch.txt) from source
   `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`.
2. Apply [S1 grouped noise lookup](V3-S1-GROUP-NOISE.patch.txt) and
   [808 compact raw meter](V3-808-COMPACT-METER.patch.txt). These are the
   only two source differences from plain V3.
3. Build the matched vendor diagnostic using the complete
   [V3-P0 flags](V3-P0-WORKING-BASELINE.flags.txt), JieLi PI32v2
   20260730.1, AC79 SDK V1.2.14, the original preset and BREAK packs, and
   the same matched per-unit optimization settings used for V3. Run this
   at 396 MHz in the strict emulator with the established Bluetooth
   controller fixture. These instructions do not authorize flashing.

| Item | SHA-256 |
|---|---|
| S1 source after reconstruction | `af9bf4b355b4309ca0c06b8aaa5507100c190752136b01683d0bdafaba4a1845` |
| 808 source after reconstruction | `e272fe405693c9f1d5c21f2adb85ed170a8b6cc95e7b665593bd0c95aa681ca8` |
| Full flag list | `11fa1cd4230df13fdcefd1e437708c0d6bb9a171d9a63bcb75c35cee4b1d167b` |
| Validated Pro ELF | `22bca32fc55203ac4aa84694afa5d827eb88570d1953ea349d1784988259b81c` |
| Raw Pro FWSC | `467247e0b90a0d8c27b3a0c7f6e665999a1f85843f5a18c3fd29611e9250e0ca` |
| Staged Pro FWSC | `f01f5805dcd2829f12efd5372ff8cd9c3f5971138731063711e6b50151b85d75` |

## Historical comparison

Matched 8.5-second Pro replays, same fixture and tape within each row,
671 independent refills per arm:

| Preset order | V3 → V3-P0 missed refills | V3 → V3-P0 peak | Firmware-late callbacks |
|---|---:|---:|---:|
| #863/#637 | 2 → 0 | 11.694 → 11.408 ms | 1 → 0 |
| #637/#863 | 1 → 0 | 11.607 → 11.426 ms | 1 → 0 |

Guard activated in both orders. The result is a historical matched-control win,
not a pass against the 10.809 ms bar. Combined Elite, other heavy
placements, and complete one-minute runs are open. Scheduling and the
ordered final mix are unchanged. Chicago, Miami and 909 candidates in the
[parallel engine trials](PARALLEL-V3-ENGINE-TRIALS.md) are not included.
