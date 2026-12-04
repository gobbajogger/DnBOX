# Combined good-changes profile: exact oscillator + Room/Phaser work reductions

**Newest cumulative Pro option:** [LLVM + native Bluetooth + retained audio savings](../../../../../native-ble-prototype/integrated-good/README.md). The legacy-control profile below remains separate.

**Latest accumulated profile:** [exact inline Room high-pass and good-flags.txt](room-highpass.md). See the [duplicate audit](inventory/README.md) and [full minute results for the earlier two-change stack](one-minute.md). The short comparisons below remain pinned to the earlier two-change build.

Both implementations are now in the same `firmware/src/dsp/s1c/s1c.c`, under independent opt-in diagnostic flags. No production setting changes. Use `band-flags.txt` as the **combined** profile. Keep the oscillator shortcut with the XIP fallback layout it needs; the placement change alone was slower. Keep this opt-in combined branch for incremental replay, not as a claimed release.

- Oscillator: restore the verified conservative integer edge test, skipping only zero band-limiting corrections. Exact fallback and phase progression unchanged. [Proof and placement control](../native-bandlimiting-cost/README.md).
- Room and Phaser: rebase the dependency-specific fixed-point tests onto this source; the existing room span and phaser hoists no longer bail out merely because an unrelated smoother moves. Bitcrush and delay keep their original coarse admission and arithmetic. [Earlier wet result](../pro-held-crosscheck.md).
- Keep out one-off candidates that reduced peak but made a separate authored/service case worse. The independent 909 coordinate and 808 tom trials had such regressions. Revisit only when their net contribution on the integrated profile is demonstrated; do not silently drop musical features.

## Short native 2×2 comparison

Strict 360 MHz Pro, 8.5 seconds, same controller, loader, pack and held MIDI tape per row. All eight captures had **352/671 independent failed halves**, **176 firmware XRUNs**, and **one guard**. All PCM matched byte for byte within each order.

| Held pair | Stock | Only oscillator | Only Room + Phaser | Both in one build |
| --- | ---: | ---: | ---: | ---: |
| #867/#900 | 15.025 ms | 13.936 ms | 14.990 ms | **13.919 ms** |
| #900/#867 | 15.045 ms | **13.888 ms** | 14.999 ms | 13.907 ms |

Stacked is 1.106/1.138 ms faster than stock but adding the second change to the oscillator is just 17 µs better in one order and 19 µs slower in the other, comparable to changes in absolute DMA phase. This is not an additive speed claim, and the 10.809 ms/zero-dropout gate remains red. The sustained one-minute comparison is separate.

Host 906 + 14 directed edit runs matched PCM and typed engine state in all four feature configurations. The effects-only and combined harnesses also explicitly test signed zero and every moving smoother slot. The combined build admitted 5,863,635 / 406,498 exact oscillator shortcuts across those host runs. Pro combined app 551,656 bytes (1,016 B free), ordinary RAM 99,504 B and audio pool 123,984 B unchanged. No delay buffer, timing gate, voice count, tail or sample feature cut. Disabled-flags build app differs by the 4-byte embedded DNR3 build link ID only; matched raw audio and firmware features are not inferred from that alone. No hardware writes or Nightly.

## Reproduce

Pinned stock source `e54b8f647f8afb187b9e5774686dca3f9ba10f8d`. `restore.sh` prepares inputs. The integrated tree is equivalent to applying `stacked.patch` once to that pin. The baseline uses the original source and `native-flags.txt`; the integrated source uses the same flags for oscillator only, `wet-flags.txt` for effects only, `band-flags.txt` for both, and `unset-flags.txt` to verify disabled gates. Use the same vendor SDK/settings and calibrated DMA runner as [the preceding checkpoint](../native-bandlimiting-cost/README.md). `run-short-matrix.sh` runs both unlike orders; `score-stack.py` compares artifacts and computes the interaction. See `pins.json` and `short-*.json`. `run-minute.sh` and `score-minute.py` use the existing 256-event, 60-second-active stress plan. Do not equate minute results with the entire release suite.

Continue with one integrated candidate as the reference for the next exact improvement instead of rerunning unrelated patch islands. Compare the next change against the combined source, and keep it there when it makes that build better without changing sound or regressing the hard cases.
