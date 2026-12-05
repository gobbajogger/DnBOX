# Fixed-VMA 909 leaf, held Pro #867/#900 A/B

A short strict diagnostic of one protected SRAM placement, under the
same 8.5-second Pro #867/#900 held tape. Both arms use LLVM 23.1.6-2
with the native Bluetooth backend linked and the radio **off**. Neither
arm enables copying the full hot code or the executable Delay lease.
This is not qualified Bluetooth performance, a physical result or a
timing improvement.

| Metric | Flash, same indirect call | Fixed SRAM routine |
| --- | ---: | ---: |
| Peak render | 14.789 ms | 14.795 ms |
| Independent missed refills | 351 / 685 | 351 / 685 |
| XRUN / guard | 176 / 1 | 176 / 1 |

The complete PCM matched byte for byte, and the set of failing DMA
edge IDs was unchanged. Absolute DMA arm moved by 11,631 recorder
ticks (4.039 µs at 2.88 GHz); the 6 µs peak difference is not a
phase-matched slowdown. Both arms miss 10.809 ms by nearly 4 ms and
must not be promoted. Both passed the normal build/ROM checks and
left 136 B of application flash. No virtual NOR writes; each output
NOR matched its own seed. Native RAM readback confirmed program
indices 866/899 (presets #867/#900) and the exact six held notes
48, 52, 55, 59, 62, and 65 on each lane in both arms. The input
project fixture uses both kits and BREAK.

The 194-byte machine body of `d9_tom_stick` is identical between
flash (0x02001C14) and fixed SRAM (0x01C08000), has no internal
relocations, and matches the final candidate RAM bytes at that
address. Direct PC-relative form was rejected by the normal ROM
check (disassembler printed the negative branch displacement as a
ROM-looking value). Both compared arms instead use the existing
`FM1_BASE` helper to retain a register-indirect target. No checks
were relaxed. The delay-ring start changed with placement; this
is a whole-build A/B of the placement, not an isolated microbenchmark.
The fixed routines addresses are covered by the existing RAM-text
guard, not the unrepaired full-copy path.

Use the [dry-link background](README.md) to reproduce the XIP
control sources, then apply [fixed-prefix.patch](fixed-prefix.patch)
instead of its tight layout patch, with hot start at 0x01C09400.
Keep `DNBOX_DIAG_SRAM_EXEC` **off**. Apply the
[same call path](leaf-call.patch) to both arms, then the
[section attribute](leaf-section.patch) to the SRAM arm only.
Exact evidence hashes are in [leaf-receipt.json](leaf-receipt.json).
No binary, default, partition or guard change is proposed.

Next test a materially larger set of measured hot routines or
critical-path scheduling before spending more time on tiny leaves.
