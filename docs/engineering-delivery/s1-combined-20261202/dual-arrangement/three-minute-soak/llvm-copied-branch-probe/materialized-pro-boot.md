# LLVM Pro materialized copied-code boot

An opt-in scratch build now boots in the strict emulator. The ordinary ROM,
native build and firmware guards were not disabled. The supported compiler and
firmware paths have not been changed. This candidate fails the heavy playback
bar. It is not a release or a physical-device test.

## What changed and what was proven

The scratch patch materializes 84 permanent and 220 lease record edits with
138 deduplicated XIP veneers. The independently decoded plan matches the actual
final ELF, and the host copy routine produces the expected entire 68,288-byte
SRAM code image. The original XIP fallback bytes are unchanged. Reject malformed
tables before any write in the affected copy; tests cover bad CRC, bad opcode,
out-of-bounds, overlapping records and stale source bytes.

Relative fixups alone failed in the emulator: both idle and heavy seeds halted
on data at 0x01C41996. That maps back through the old copy delta to the uncopied
flash-only fm1_audio_irq_body. The indirect entry macro added the delay without
checking that function's linked placement. The opt-in bounds check now leaves
out-of-copy functions at their linked XIP addresses. This is a diagnostic
correctness fallback, not a performance optimization.

The final guest RAM proves the permanent copy matched all planned bytes in both
runs. Idle also matched the active lease copy; heavy reclaimed the lease
(`fm1_delay_code_delta=0`) and kept the permanent copy unchanged. No guest reset,
fault record or virtual flash erase/program in the two final LLVM runs.

## Matched 5.5-second Pro smoke

Same pinned e50ceae source lineage, controller a334208b…, published OTA
720852f6…, AC79 V1.2.14, exact #867/#900 journal or idle project, and strict
public d4afcda emulator with DMA witness. Cold virtual NOR only. LLVM USB
enumerates at 911 ms vs JieLi 846 ms on the heavy seed. Input schedule is shared,
but DMA arm/edge phase is not; the two heavy results are not a phase-matched
compiler-speed comparison. Nor is the per-site audio comparison established.

| Profile | Boot outcome | Peak | DMA failures / scored flips | XRUNs | Guard |
| --- | --- | ---: | ---: | ---: | ---: |
| LLVM, idle | No reset | 4.205 ms | 0 / 405 | 0 | 0 |
| JieLi, #867/#900 | No reset | 15.033 ms | 93 / 410 | 47 | 1 |
| LLVM, #867/#900 | No reset | 14.643 ms | 92 / 404 | 46 | 1 |

The LLVM app is 551,280 B with 1,392 B spare and pool margin 688 B; the
JieLi control is 550,860 B. This bounded diagnostic does not retain LLVM's
initial flash saving. No claim of improved performance, equivalent audio, valid
Elite behavior, or zero dropouts. The two LLVM witness traces SHA-256:
idle `7503119c379dc3c327657d18e8078ec5dbf88dfb772b6e9a10fc6967aa1c5e55`,
heavy `fde3f518d64cca09904dce3215235dc3bcfbb74b8bf0490a14cf5bcb8d291351`.
Final LLVM ELF SHA `ef611d12631deffa33cfad1d6e85cbdc9d51eebd6c9e11b4e0e5791767b9028b`.

## Reproduce without modifying a keyboard

Use an isolated scratch checkout of the pinned source, the
[original compatibility patch](../pro-compiler-compat-scratch.patch), the
[retained-relocation wrapper](retained-relocs-wrapper.patch), and then
[scratch-materialize.patch](scratch-materialize.patch). Do **not** also apply
scratch-reserve.patch. This patch expects `/tmp/dnbox-census/{veneers,fixups}.ld`
in the build environment. Seed each with `LONG(0)`, add
`-DDNBOX_DIAG_COPY_FIXUPS=1` to the exact Pro nightly-direct flags and compile
the blank diagnostic, which must not boot. Use the pinned ISA codec to run
`PYTHONPATH=/path/to/pi32v2-isa python3 materialize.py BLANK_ELF /tmp/dnbox-census`.
Rebuild with identical flags and run `verify_material.py BLANK_ELF FINAL_ELF`
with the same PYTHONPATH. It extracts the two exact copy images and table.
Build test-exact.c and use the printed split value (39,264 for this ELF)
to verify the host application of the full plan.

Next: make the linked placement of entry points predictable and reduce the cost
of runtime fallback without weakening bounds. Then require independently
aligned control/candidate captures, a one-minute heavy playback and complete
Elite/Pro acceptance before changing the supported toolchain.
