# Compiler-only Pro preflight: JieLi vs PI32v2 LLVM

On the isolated Pro direct-playback profile, both arms use DnBOX source e50ceae7a118fe44b743a7ff13dcf8cf2efed236, the same diagnostic flags/settings, AC79 V1.2.14 SDK inputs and standard header set. No source was changed apart from an identical linker-script clarification in both scratch arms. JieLi 20260730.1 is the control; the candidate is the [published PI32v2 LLVM 23.1.6-2](https://github.com/jvitkauskas/pi32v2-llvm/releases/tag/pi32v2-23.1.6-2) x86-64 asset (SHA-256 b9aa6878a3e9863d54f7dea96ec5dd2e4f438b02a1503f7b042fa601bb5e4c22), with the upstream drop-in wrapper and its pinned runtime. Do not mix toolchain results with the prior wet diagnostic timing: this is a freshly selected identical-source comparison.

LLD assigned the unqualified .dnr3 output section to the app XIP region even though it has its own existing fixed flash address. Both arms explicitly assign .dnr3 to 0x020B5000 length 0x2000, with its original checks and address intact. On the JieLi control, this changes zero sizes and only 4 app bytes / 8 DNR3 bytes (the build's region-link ID as derived from the script and reflected in both records); loader, XDATA and FITTAB are byte-identical across old vs explicit linker map.

| Metric | JieLi control | LLVM link |
|---|---:|---:|
| App image | 549,144 B | 536,888 B |
| App flash free | 3,528 B | 15,784 B |
| Pool margin above reserve | 688 B | 688 B |
| RAM .data+.bss | 99,520 / 99,840 B | 99,708 / 99,840 B |
| Extracted DNR3 code/data | 5,476 / 8,192 B | 5,192 / 8,192 B |

The 12,256 B app reduction is a **size result only**. All compiler comparisons must requalify RAM-hot transfers, audio parity/timing, the controller, and the startup/loader contract. The candidate runs through native link, but the normal build rejects ROM-looking immediates 0xFFC0FFCF and 0xFFCE0064. No valid LLVM firmware package or playback result was produced; the guard was not disabled. The disassembly shows the first immediate combined with a register using AND before a fixed debug-register store (`fm1_cstart`, 0x0203E4C6). The second is added to a scalar and enters unsigned multiply-high/shift arithmetic before a fixed structure field store (`original_chicago_mastercomp_set`, 0x020642BE). These are plausible arithmetic false positives, not verified evidence that the full runtime is safe. Extend the guard's proof and test real pointer escapes before permitting a candidate package. For future playback, stamp the same controller image on both arms and pin the same loader where isolating the app. No flash, publish, or release.

## Independent instruction cross-check

Built the recorded public emulator revision d4afcda318d3e66decfc51bf6e24b2272f6bc86b with the repository's DMA witness and public direct-playback patch. Ten DMA witness unit tests pass; the separate headless decoder independently decodes both flagged sites identically. At 0x0203E4C6 the literal is loaded into r0, ANDed with r4, and stored as **data** at [r12+828]. At 0x020642BE the literal is loaded into r2, added to r3 and used for an unsigned multiply-high/shift chain; only the derived output is stored as data at [r0+40]. The guarded package build still fails, unchanged. No LLVM playback has run.
