# Pro held Bass A/B: 808 shaper shortcut screen

**Opt-in candidate only, not enabled.** The 4.580-second Pro emulator replays use the production-loader mirrored #867/#900 project, 12-event ordered MIDI prefix, 360 MHz strict/no-skip runner, vendor toolchain and same legacy controller. Anchor source `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2`; stock ELF `78d78c273765823e4708ab6aa0a609685f69da1f091dc0ecd9fb146296e5dbf8`; candidate ELF `d739322fc4cf6be8a922f28657a0655ae22778d7b7e8048b95cd6516e81bcdc3`. The candidate changes two BD/SD call sites to skip the shaper only when both input and history are exact positive zero. It uses the old path otherwise, including nonzero input, negative zero and nonfinite values. The vendor package was regenerated with its own checked DNR3 link table. Existing assets and controller are unchanged. App +32 bytes; 1,928 bytes XIP free; ordinary RAM and pool unchanged.

| Order | Peak ms, control → candidate | Failed DMA flips / 331 | XRUN | Guard |
|---|---:|---:|---:|---:|
| Forward | 12.363 → 12.272 | 12 → 8 | 6 → 4 | 1 → 1 |
| Mirror | 12.028 → 11.907 | 8 → 7 | 4 → 4 | 1 → 1 |

Both candidate runs executed S1 from SRAM, with no reset and no NOR change from their staged inputs. No physical device qualification. The stock and candidate DMA clocks have identical cadence but candidate arming occurs 13.167 µs later forward and 13.262 µs later mirror.

## Causal spot check

The second pass used a passive observer. Checked all 19 selected guest sites against machine bytes, and checked sample-state addresses. PCM, DMA, terminal RAM, staged flash and package were **byte-identical within each image/order** between passive and unobserved runs. This A/A check does not claim identical PCM between the candidate and control after a missed refill.

- Forward, musical frame 164352: same natural route and same two worker 808 jobs. Their measured wall times were 1,341.515 → 1,286.648 µs and 1,294.860 → 1,233.280 µs. Final ready was 89.390 µs earlier in absolute guest time, making e324 by 4.504 µs at the candidate's own deadline. With the original clock phase the candidate's final ready marker would still be 8.663 µs late. This is real work saved, but does not establish phase-independent recovery.
- Mirror, frame 163328: final ready was 77.221 µs earlier. The first later activation of its target bank moved from physical e322 to e320. Forward e332 and mirror e329 are newly failing **physical IDs**, both after render-to-bank timelines had diverged. The observed movement invalidates treating those IDs alone as same-work regressions. It also does not prove that every later same-work callback improved.
- Guard still activates, both orders miss the 10.809 ms target, and audio parity after differently timed dropouts is not a valid sound-quality test. The change adds a branch to the nonzero gate path. Check representative kick/snare attacks and retriggers in native replay before a full minute or adoption; validate independently that these paths do not add new actual regressions.

No timing, tail, buffer, scheduler, model or release settings were changed.

## Explicit kick/snare retrigger screen

Same short project and transport, with eight matched USB strikes on channel 11: normal and accented kick/snare pairs before the held chord and under heavy polyphony. Both images reached the actual kick and snare trigger entries in all four event windows; observed render-frame anchors were compared independently. Staged project, armed DMA cadence, capture length and live SRAM admission were checked; no flash or hardware write.

| Order | Peak ms, control → candidate | Failed flips | XRUN | PCM |
|---|---:|---:|---:|---|
| Forward | 12.499 → 12.433 | Same 12 IDs | 6 → 6 | Byte-identical throughout |
| Mirror | 12.124 → 11.969 | 8 → 8; e320/e323 recover, e324/e325 newly fail | 4 → 4 | Identical through half 321 |

Forward's 10 actual trigger track/velocity/render-frame anchors match. Mirror's first two strike pairs match; the later two pairs land +512 rendered frames relative to control after the physical refill pattern diverges, despite identical sent USB events. This leaves their same-work comparison unqualified. The raw PCM difference first appears on half 322, after the physical refill streams first differ. Guard fires in all four captures. Retain the verified speed evidence without enabling the candidate or treating unchanged total failures as full parity.

## Same-image 32-frame span experiment

A separate diagnostic firmware selects the settled BD/SD body once per `voice_run` span, after checking closed gate and exact positive-zero history. Noneligible spans keep the original inner shaper path; no per-sample selector. Host control and candidate (both diagnostic selector settings) matched 5,041 state/audio records and the separate fallback-span test with UBSan. The diagnostic Pro image linked with 824 bytes XIP free and unchanged ordinary RAM/pool. 6,872 direct relative transfers audited with no copied-domain escapes. Exact test ELF `002e3a3c50a5ffd9ad5b9f804d27fa2d1e3545b1fb4dd566de6f107666cb55b3`.

Both arms of each order used the same firmware image and staged NOR, same 20 USB sends and same single diagnostic-byte injection tick at 4,290 guest ms. Clock phase matched exactly, as did the DMA records and corresponding PCM for all 308 pre-selector edges. Native probes observed the selected BD/SD path only in the enabled arm, with 567 forward and 631 mirror dispatches. S1 SRAM admission was independently rechecked on all arms.

| Order | Peak ms, disabled → enabled | Failed flips | XRUN | PCM |
|---|---:|---:|---:|---|
| Forward | 12.562 → 12.448 | 14 → 12, no new failed IDs | 7 → 6 | Byte-identical |
| Mirror | 12.213 → 12.006 | 8 → 8, e320/e323 recover; e324/e325 become failed | 4 → 4 | Same through half 321 |

Forward matched all 10 observed trigger anchors. Mirror repeated the two heavy kick/snare pairs at +512 rendered frames, even with exact DMA phase. This rules out the image-to-image arm shift as a necessary explanation. The production render setup drains pending MIDI at the render boundary, so changed callback timing can move the rendered-frame assignment of identical USB sends; proving exact enqueue/dequeue cause requires a separate witness. Guard remains active and both runs exceed 10.809 ms. Diagnostic variant remains off; not a firmware release or a recommendation to spend the additional 1,136 flash bytes.
