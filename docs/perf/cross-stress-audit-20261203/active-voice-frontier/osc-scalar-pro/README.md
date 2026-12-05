# Scalar oscillator-output diagnostic: matched native Pro

One opt-in source change, explicit scalars instead of the two-element output array in the same generic oscillator pair. It retains each phase update, each multiply, and the balance MAC. Host complete raw parity passed on 906 factory presets plus 14 directed release/retrigger and control rows; an intentionally corrupted output failed. The frozen native app manifests differ only at `original/s1c.o`; the unmodified re-link reproduced the canonical text, RAM code, core 1 code, data and complete packaged app payload byte-for-byte.

The Pro native link fits with 472 B app flash free (previously 424 B), unchanged 688 B pool margin above the 8,192 B reserve. `voice_run_generic` shrinks 3,438→3,398 B; static stack-reference instruction sites fall 63→51 and the identified oscillator result store is absent. Static counts are not a timing claim.

| Pro fixture | Peak ms | XRUN | Failed DMA of 669 | Guard |
| --- | ---: | ---: | ---: | ---: |
| #656/#627 dense kit bursts, six voices each | 14.008→13.976 | 155→153 | 309→302 (+19/-26 physical IDs) | 1→1 |
| #867/#900 both lanes wet, six voices each | 12.140→12.021 | 44→28 | 87→53 (+35/-69 physical IDs) | 1→1 |
| #867/#900 light release/retrigger, both lanes wet | 9.786→9.803 | 0→0 | 0→0 | 0→0 |

Matched project/tape/relative DMA cadence, actual sender output, terminal loaded programs/FX/roots, both kits and five BREAK loops, and unchanged virtual NOR. The light control's complete PCM is byte-identical. No audio parity claimed between runs with sustained misses. The second heavy candidate run was repeated cleanly and reproduced complete raw RAM, PCM, DMA and score. Replays use strict native emulation, not a physical keyboard. Retain as a measured diagnostic only; no release gate or default behavior change.
