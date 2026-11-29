# Exact single-partial pitch sweep: rejected for performance

Diagnostic only. No integration, installer or device writes.

Base: `1c6f0ed943c96d90e46c70914e526866300aab67` plus `guarded-dsp/latest/live-chicago/firmware.patch` from `064728b6fa381deb081ce862f71941c56748b1f1`. Preserve the original drum909.c as `original.c` before applying `sweep-one.patch` to the source root `base`. With the fixture generated table headers, run `bash test.sh` (script expects `base` beside it). The targeted test failed as intended before the patch (no admitted sweep frames). Afterward, both O0 and O2 matched all four audio buses and full kit state in the 64,335-frame tom run (8,206 admitted) and 23,280 additional whole-kit blocks. This is a host oracle, not native parity proof.

Build with `guarded-dsp/build-diagnostic.py`, Pro, `stock-delay-909-settings.json`, using the pinned checkpoint flags for the control and `variant-flags.txt` for the candidate. Stage with `fixture/stage.py` and run `fixture/replay-live-arp.py --offsets 0 --diagnostic-full-tail` using the matching layout and original-delay controller template. Both linked; the candidate reduced available XIP by 496 bytes, leaving 2,176 B, with 2,048 B above the pool reserve on both. Same project, notes, sample, controller, and tapes; both verified the intended load. The older emulator cannot independently witness DMA refills. Do not compare the firmware counter directly with the newer independent refill counts.

| Pro | Peak callback | Firmware XRUNs | Nonzero same-bank repeats |
|---|---:|---:|---:|
| Rebuilt control | 15,375 µs | 116 | 115 |
| Specialized sweep | 15,582 µs | 118 | 117 |

Do not promote. The archived wide diagnostic took 26.307 core-ms on its worst callback; at zero migration cost it would need 4.689 core-ms less total work to reach 10.809 ms. That is a bound on that packed-delay diagnostic only, not the original-delay candidate.
