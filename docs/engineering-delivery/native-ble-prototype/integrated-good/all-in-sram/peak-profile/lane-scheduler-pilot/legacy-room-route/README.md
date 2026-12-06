# Existing Bluetooth: same-image Pro room/scheduler route screen

This Pro emulator-only diagnostic keeps the existing Bluetooth stack. Same sealed app, same published legacy controller, same project and same 12 MIDI note-ons within each A/B. The only intervention is one emulator write after the stock app has booted; it chooses mask 0x06 (808 + bass A) or 0x0A (808 + bass B) for dual-Synth-One only. Both masks keep 909 on core 0 and preserve source mix order. Music starts at 8250 ms, note-ons begin at 9100 ms. Both held scenes use six voices per lane with kits, BREAK, Delay and Room. A passive store witness confirms 422 dispatches on the requested route in the measured window per arm. The audio worker remained active at the end of all four runs.

| Placement | 808+A peak | 808+B peak | Failed refills (same IDs) | XRUNs and guard |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 13.728 ms | 13.690 ms | 350/462 both | 175 and 1 both |
| #900/#867 | 13.947 ms | 13.621 ms | 350/462 both | 175 and 1 both |

There are no new or recovered refill IDs in either match. The paired physical DMA arm tick is the same. The PCM streams differ in 10 and 14 halves respectively, all before the held USB notes and before the first failed refill. The different early PCM already rules out enabling this forced policy. It is not attributed to the heavy dropout interval. Stage receipts align 421 complete job spans by ordered job argument and show where elapsed mix-stage intervals move; they do not split productive work from dependency spins. No route is enabled. Still well outside the 10.809 ms/zero-dropout gate.

The stock replay starts with one identical priming edge, then disarms and resets before reaching the app. USB configuration is at guest 7945 ms; the corrected run stages its selector at guest ≥8150 ms. The raw epoch sequence and boot prime are checked and retained in the receipt. The standard independent scorer is applied to the single complete, continuous app epoch; only the one pre-app PCM half is excluded. No post-arm event is dropped. An earlier short preflight before USB configuration was invalid and is not included in the comparison. No NOR erases/programs.

## Reproduce

Use the parent lab's pinned source/fixture/emulator instructions and the Room candidate source from the minute test. Apply the route selector and the two small diagnostic fit patches here. Do not copy native radio inputs into the legacy build. Compile with the pinned JieLi 20260730.1 toolchain and AC79 SDK V1.2.14. Vendor link reports 550,040 B app (2,632 B headroom), 100,524/100,608 B ordinary SRAM, and 121,936/132,096 B pool. The stock controller range is unchanged. The two-S1 diagnostic moves 768 B of the existing RAM/pool boundary, uses the opt-in stock 6 KiB tape and leaves Chicago scheduling in flash; none of these are promoted. The native Room/LLVM image and this comparison are not directly speed-comparable. Raw diagnostic ELF SHA-256 `c839b5d787193796ee7e8714ba42785d4e4ce6af44fff2a747135cddaf991156`; pre-controller package `91b3cb276b6bcee7125d5224e74b5ddf6143335ae2fca5eebdf9ae9263381236`.

Use `build-legacy-route.sh` beside the flags with the recovered source. Apply the probe to the existing strict emulator and rebuild it, then use `run-routes.sh` with that lab and score `compare-routes.py runs`. The stage comparison is a separate diagnostic: `compare-stages.py runs 867-900 900-867`. The source and derived receipts are a draft checkpoint, not a package or release.

Next: keep the current Bluetooth stack, localize the early PCM divergence, and distinguish inter-core busy-spin from the remaining S1 and FX work on the legacy setup. Do not add a different Bluetooth stack, delay buffer, threshold relaxation, or speculatively pick a winner from peak timings.
