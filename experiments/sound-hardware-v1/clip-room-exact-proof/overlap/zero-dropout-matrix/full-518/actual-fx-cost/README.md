# Full #518 Pro: effects cost and exact DSP trials

Scope: isolated development diagnostics only, with the stock JieLi compiler and pinned 360 MHz emulator. Six held notes on #518 “Done that,” active Chicago, both drum kits and the original 909FL BREAK loop. No package published or run on a device. All runs have the expected runtime engine/kit/BREAK state, zero skipped cycles and no flash writes. Rebuilt unchanged control matches the prior ELF, package and PCM hashes.

See [full results and file hashes](replays.json). The hard bar is **10,809 µs with zero dropout evidence**, and the app code margin is 1,024 B. These runs do not qualify.

## What the switches do versus the cost of the DSP

On the unchanged firmware, changing only the #518 effect switches did not materially change peak or repeated playback. Room8 kept running internally with its wet mix switched off. To measure the cost of computation, the separate diagnostic build explicitly bypasses Delay and the whole Room stage when their target switches are off. It is one identical ELF across its four arms. The guarded wet-to-wet comparison also shows the small perturbation from changing code layout, so the four-arm result should not be interpreted as exclusive processor cycle counts.

| Same diagnostic ELF | Peak µs | Late reports | Completed halves | Repeated spans / frames |
|---|---:|---:|---:|---:|
| Both actual stages on | 20,778 | 172 | 443 | 171 / 87,552 |
| Room only (Delay computation off) | 19,956 | 171 | 443 | 171 / 87,552 |
| Delay only (Room computation off) | 19,084 | 171 | 444 | 170 / 87,040 |
| Both actual stages bypassed | 18,676 | 172 | 443 | 171 / 87,552 |

Removing both costs only 2,102 µs at the observed peak and has no net cadence improvement against its matched wet diagnostic. The effects-off diagnostic still misses the time bar by **7,867 µs**. Even before six Synth One notes enter, the unchanged mix has 7,680 repeated frames after transport starts; 78,848 repeated frames overlap the six-note steady interval. The base workload has a throughput problem independent of effects. Do not remove effects, reduce voices or relax the deadline.

## Exact optimizations evaluated in parallel

- **909 sample interpolation:** move the exact power-of-two scaling after the signed sample difference/interpolation without changing the decoder or stepping. Actual composed 909 C: 23,280 blocks each at O0 and O2, four output buses and all 7,648 state bytes matched. It gains 32 B app margin but drops one further service and repeats 512 more frames on the full Pro workload (20,754 µs vs 20,795). Reject for cadence.
- **Post-Room quad:** keep chronological Delay/Room history and pool geometry, tile only the wet/master compressor and widening suffix. Worker reports 9,807,168 exact stereo frames across 694+INIT with complete state and fault checks; 31,553,068 exact stereo suffix frames each at O0/O2. Native Pro peaks at 20,541 µs, but repeats 512 more frames, completes one less half, and leaves only 756 B XIP. Reject despite lower peak.
- **[808 frequency/Q memo](808-key-cache.md):** exact in 13,021,805 host frames. Matched archived comparison, not the newer guarded control. Lower peak and repeated frames but eight extra late reports. Reject.
- **[Change 808/core overlap and then advance Chicago preparation](local-808-pipeline/README.md):** 25,399 and 25,621 µs respectively, fewer services completed and more frames repeated. The lower software late counter is not a win. Reject both.
- **Synth One voice math:** no proven large exact simplification for this fixture's envelope, independent oscillator phases and ladder ordering. As a negative control, factoring the oscillator gain changed 339,086 of 1,000,000 modeled binary32 samples; do not pursue that rewrite as exact.

## Reproduce

Use the composed guarded source and build pattern documented in [the preceding stock-codegen experiment](../stock-codegen-rng/README.md), with matched project data and controller image. Use independent source copies for each patch. In Pro the stock companion controller SHA starts `a334208b`; the standard FDATA and project object hashes are unchanged. Save each native ELF as `pro.elf`, original build output as `pro.fwsc`, and the source-specific offset listing as `layout.s`. Use `stage-replay.sh` with pristine seed, project and pinned emulator, and `full-receipt.py` for the wet arm in `run/`. Use `ablate.sh` for each switch sweep. Use the same ELF for all four arms, and do not use bypass patches outside diagnostics. `replay-table.py` accepts the replay root and validates the workload witnesses. `host-909.sh <composed source>` independently repeats the native variant's two host checks. No replay output binaries are committed.

## Full-quality comparison

The default baseline's built-in overload guard engaged once (native `eng_guard_count=1`, `guard_applied=1`, terminal `drum808_quiet=0.0032f`). This is the pre-existing emergency 808 tail cutoff, not a new optimization. For a no-quality-cut reference, repeat the wet run with the existing `-DX0X_DIAG_DISABLE_LOAD_GUARD=1` flag and otherwise matching build, project and runner. That compile removes the adaptive guard code and its RAM symbols. It measures **20,784 µs, 172 late, 443 complete, 171 repeated spans (87,552 frames)** and 1,552 B XIP free. Do not interpret the 11 µs lower peak as a throughput win; it repeats more. Use a no-shedding comparator for final acceptance, along with an independent continuous-audio witness. It is not acceptable to claim that the normal overloaded release-style replay preserved all tails just because a patch left the algorithms unchanged.
