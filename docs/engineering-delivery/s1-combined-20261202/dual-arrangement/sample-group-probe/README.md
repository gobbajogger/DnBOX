# Grouped Synth One rendering reduces heavy-replay misses

Test only. Same direct DMA and 10.809 ms release target; same synth controls, voices, authored FX, PCM arithmetic order, both full drum kits and BREAK tape. Physical hardware was not exercised. No default change, merge, added audio buffering, Nightly publish, or guard relaxation.

The previous shared-control experiment still called the generic kernel separately per voice and regressed. Here the serial generic path invokes one kernel per sample across the admitted voice slots. Preserve per-slot order, the sum's initial word and RNG consumption; singleton paths return the exact term without an extra +0. Prepared, mono and partial-worker paths keep the original dispatch. This removes multiple calls and associated setup without a second copy of the kernel. The first changing-count version missed the RAMHOT and delay-ring end by 8 B; the boolean specialization for the existing six-slot count fits.

Apply `sample-group.patch`, not the rejected prototype, on top of the pinned inline-pair baseline. Build with `group.flags` and the unchanged-ROM-check r3 disassembly input from [the preceding probe](../frame-control-probe/). The full native relocation audit found 6,977 matching direct transfers per model, 51,200 B permanent code and 84,736 B delay-backed code, with the full delay ring and no audio queue. Flash free is 140 B Elite and 148 B Pro, and both preserve 688 B above pool reserve.

Exact host 906-bank and 13 live-edit streams match baseline PCM, normalized voice state, RNG and LFO. The native load witness records both expected programs, all six held roots per lane, both Delay/Room on, eleven 909 and eleven 808 rows hit and recorded BREAK looping/output. Guarded runs with differing refill counts are not a byte-identical native DAC sound-parity claim.

| Exact 8.5 s phase-0 replay | Peak, base → grouped | Firmware XRUNs | Bad DMA edges of 669 | Guard |
|---|---:|---:|---:|---:|
| Pro #867 + #900 | 12.978 → 12.726 ms | 174 → 153 | 347 → 305 | 1 → 1 |
| Elite #867 + #900 | 13.236 → 12.975 ms | 174 → 167 | 347 → 333 | 1 → 1 |
| Pro #657 + #900 | 13.219 → 13.019 ms | 175 → 170 | 350 → 337 | 1 → 1 |

Not release qualified. The hard #867 + #900 run is still 1.917 ms over target on Pro and 2.166 ms on Elite. Continue from this isolated source patch, with independent band-pass fast-math parity checks still in progress. Do not claim broader scenario coverage or publish an installable release.
