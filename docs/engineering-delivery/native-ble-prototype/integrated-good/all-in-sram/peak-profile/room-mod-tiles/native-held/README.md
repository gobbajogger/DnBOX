# Native held screening of modulated Room tiles

A freshly sealed Pro radio-off control and opt-in candidate, with the same reconstructed loader, same verified radio object, no legacy controller, same project and same 12 held-note events per order. Both use the sine incumbent and not the rejected scheduler estimator. These are native emulator results, not hardware. The candidate kept the full Delay and protected SRAM, with 99 permanent fixups and 32 verified veneers (control 97/32). App bytes 548,712 → 548,960; ordinary SRAM and audio pool unchanged at 96,508/99,840 and 123,728/132,864. Protected hot code 36,932 → 37,128 B; exact ending bytes and zero Delay lease checked in all four replays. No virtual NOR writes.

| Presets A/B | Peak control → tiles | Failed DMA refills / 685 | XRUN | Guard |
|---|---:|---:|---:|---:|
| #867/#900 | 12.945 → 12.778 ms | 334 → 301 | 167 → 152 | 1 → 1 |
| #900/#867 | 12.808 → 12.496 ms | 327 → 276 | 164 → 141 | 1 → 1 |

A positive short screen in both unlike placements. DMA arm shifts 31,925 ticks (about 11.09 µs) within each pair, so this aggregate result does not attribute individual edge recovery or imply identical phase. PCM during the impaired replays differs; the [complete host PCM/state proof](../README.md) is not a substitute for the clean native control. Full mirrored minute comparisons and a clean native #900 + Chicago sound check are underway. Both heavy arms still fail 10.809 ms/zero guard, XRUN and independent misses. Do not enable by default or distribute a test binary.

[Full witness receipts](held-comparison.json). Reproduce with the matching base [Room patch and flags](../README.md), repeat the [sealed lab](../../lane-scheduler-pilot/sealed-idle/README.md) with the Room macro in place of measured mix, and run `run-paired-held.sh`, then `compare-held.py LAB/held`. On the control use neither estimator nor Room macro.
