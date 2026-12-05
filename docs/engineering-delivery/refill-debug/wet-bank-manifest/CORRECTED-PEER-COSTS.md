# Critical-path costs on the corrected strict emulator

Replayed the admitted, unmitigated first fully wet #303/#649 Pro callback at frame 184832 on the corrected strict reference with a bounded opcode observer. **All six captured artifacts and all callback records match the corresponding unprofiled replay** within each firmware arm. Symbol ranges are from the exact ELF and actual copied-RAM delta; these are modeled instruction charges, not wall time or hardware measurements. The [whole callback comparison](CORRECTED-PEER-HEAVY-AB.md) contains the independent DMA evidence.

| Attribution | Core | Stock → cold K0 candidate |
|---|---:|---:|
| Generic voice loop | 0 (#303) | 3.465 → 3.465 ms |
| Generic voice loop | 1 (#649) | 3.753 → 3.753 ms |
| Cold oscillator morph helper | 1 (#649) | 0.961 → 0.781 ms |
| Waiting for peer work | 0 | 2.247 → 2.063 ms |
| Legacy controller image instructions | 1 | 0.511 → 0.494 ms |

The cold helper reduction is **180.432 µs** and the C0 wait reduction **183.565 µs**. This isolates the intended removed oscillator work, not a faster generic loop or a new controller. The chart does not add charges across cores or treat one core's wait as a second independent saving. The still-dominant common voice work is about 3.5 to 3.8 ms per lane before counting separately emitted leaves. Room completion still charges about 0.652 ms on each core, and the phaser channel body about 0.566 ms, excluding its out-of-line helpers.

The old symbol summary left about half a millisecond unattributed on core 1. Every unresolved core-1 instruction in these two scoped captures is in the same pinned legacy-controller executable range `0x02087044..0x02096070`. The range is read from the checked staged controller header, and its image hash is identical across the two runs. The shorter window collects fewer controller instructions; that is **not** an engine optimization or permission to weaken Bluetooth service.

Rebuild the corrected reference without the bounded shaper falsifier, apply [the opcode observer patch](corrected-peer-op-window.patch.txt), and run the 155 emulator library tests. The scoped emitter was built as `fm1-live-peer-op`, SHA-256 `6676fa572b022a3b0ddc3ecd74ec51bec4477f9f1289e669a67d1c447587c99e`. Copy [the launcher](launch-bank-peer-op.sh), [window resolver](peer-bank-op-window.py), and [scorer](compare-bank-peer-op.py) into the lab containing all exact prior reference captures. Bind `PEER_OP_SHA256` to the verified binary, launch both arms serially and check the [attribution receipt](bank-peer-op-addresses.jsonl). Nothing changes settings, default firmware or the release gate.

## Open the generic loop by source line

A separate line-table-only build used the exact pinned stock source and flags, adding `-gline-tables-only`. Before taking any credit, [the source-line scorer](attribute-peer-voice-lines.py) proves identical mapped start/size of the generic loop, identical RAM code/data and core-1 text, and identical application text except the four bytes of the known changed DNR3 build ID. The original runner does **not** run the debug image. It takes the debug map only for attributing the exact replay addresses. Both per-core totals reconcile to the by-function witness; source line 0 remains compiler-unattributed even where a mapping entry exists.

| Inside the generic voice body, non-overlapping source buckets | #303 on core 0 | #649 on core 1 |
|---|---:|---:|
| Main oscillator-pair code (excluding the out-of-line morph helper) | 0.933 ms | 0.828 ms |
| Envelope/control source locations | 0.446 ms | 0.447 ms |
| Inline kernels attributed to the shared S1 utility header | 0.436 ms | 0.631 ms |
| Dispatch lines | 0.222 ms | 0.222 ms |
| Compiler line 0, not uniquely attributable | 0.705 ms | 0.443 ms |

These are source-location buckets, not complete semantic DSP components: inlined arithmetic headers appear in their own buckets. The per-line evidence shows time common to both lanes in the already-folded envelope path and the generic oscillator/sample loop, not just the cold helper on one preset. A new optimization should target common work while preserving the order of the DSP, or prove an independent ready job fits on the waiting core. Do not add these estimates to parallel wall time.

The [exact line receipt](bank-peer-voice-lines.jsonl) comes from `readelf --debug-dump=decodedline` recorded at `LAB/line-probe-decoded.txt`. The recovery recipe rebuilds the pinned stock Pro profile in `LAB/src-elite` for the local line-table comparison; the directory name is historical, the actual board selection is **Pro**. Its debug-only ELF SHA-256 is `e3e2e7b47285287be8a7fddd778cd21dc59f6c5d8faf62cc35d6270aa73993d6`. Build and compare the binaries before using the source map; do not ship the debug artifact.
