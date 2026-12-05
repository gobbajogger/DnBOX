# Where the worst callbacks spend time on the sealed all-in SRAM build

The firmware package and ELF were rebuilt and matched the original hashes byte for byte. The calibrated radio-off stage and charge observations were pure reads. Each stage replay matched the originally archived short-peak package, complete PCM, RAM, independent refill counts and MIDI bytes. Each subsequent charge replay matched its own stage run byte for byte in the complete DMA trace, PCM, RAM, NOR, package and MIDI log. The line-only debug ELF was **not run**; its exact instruction bodies and symbol intervals matched all four grouped voice targets before using source lines.

| Held pair | Worst elapsed callback | Final Bass B + 808 worker finished | Final peer FX finished | Final master marker |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 13.091 ms | 12.547 ms | 13.029 ms | 13.043 ms |
| #900/#867 | 13.017 ms | 12.475 ms | 12.957 ms | 12.971 ms |

Times are relative to the actual callback start flag, not a physical DMA edge label. Both failures are already over the engineering bar before the last FX job is sent. The final FX/tail is only about 0.55 ms here, and speeding it up alone cannot close this gap. The worker mask is 10 in both, assigning Bass B and 808 to core 1. This does not isolate a causal scheduling win or imply every other scenario has that bottleneck.

There are exactly **3,072 entries into the generic renderer per core on each peak**, zero in each of the three prepared voice paths. The exclusive modeled base-instruction charge in that leaf is 3.542/3.649 ms forward and 3.660/3.552 ms reverse (C0/C1). Its source-attributed oscillator path charges 0.918/1.337 and 1.341/0.921 ms. Source-attributed envelope segments charge 0.455/0.164 and 0.164/0.455 ms respectively, including required per-voice stores; they are not savings estimates. Some instructions have no unambiguous source line mapping. These modeled costs exclude stalls and cannot be summed across cores to infer elapsed time.

Do not revive the old shared-envelope patch as-is: its later adjacent-only native implementation fit but regressed three historical controls. The full older patch expects an absent grouped route and uses fold-stage bits that would change current dispatch conditions. The [new raw operand read](envelope-operands.md) confirms duplicates on #900 only in the certified route. They move with that preset and are absent from the critical peer's route in the reverse case. Candidate priority is reducing oscillator/FM work in the existing generic route, preserving exact sample/state arithmetic. The archived bit-exact prescaled sine interpolation is a compact fit probe because this image already initializes the sine table in SRAM. Do not mix it into the measured baseline before a like-for-like test.

Raw derived brackets, timings, attribution and exact hashes: [#867/#900](report-867-900.json), [#900/#867](report-900-867.json). Original all-in [results and scope](../results.md) remain unchanged. No physical writes, radio-on timing or release claim.
