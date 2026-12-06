# Exact control routing, fixed pitch steps and phaser coefficients

Parent: `5a4605a006c9d71381634fe6740cebca180096e1`.

- Capture the unsmoothed filter, mono, band-limit, sub shape and LFO route
  selectors once before any worker snapshot. The four meaningful LFO
  destinations use the original arithmetic and the original out-of-range
  fallback. A nonzero invalid detune selector still multiplies by zero.
- For generic polyphonic voices with no pitch modulation and exactly
  stable pitch/detune and zero keytracking, reuse the oscillator steps
  after the first original control update in that render span. Recompute
  on the first update of the next span. Other controls and filter updates
  keep their original timing. The extra marker shares existing generic
  scratch; no voice-state storage or pool capacity is added.
- For the fixed-control phaser path, calculate the original increment and
  width exponential once per span. Share the phase reduction common to
  the two fast-math oscillators without changing either sine polynomial.
  Moving controls use the ordinary scalar path. The filter topology,
  oscillator math, delay/reverb capacities and release guard stay intact.

## Native linked and measured result

Strict 360 MHz pinned runner with the same five BREAKs, full kit
arrangement, effects, and exact 906-preset pack as the
[previous checkpoint](guard-onset-profile.md). Both board images pass
the independent nightly-direct relocation audit (6,997 relative
transfers). Free app flash is 1,868 / 1,876 B, permanent copied code
51,076 B, and pool margin 688 B above the 8 KiB reserve on each.

| 24 s, +5 ms | Elite peak before → after | Pro peak before → after | Failed edges / xruns | Guard |
| --- | ---: | ---: | ---: | ---: |
| 607 + 518, 12 held voices | 11,233 → 11,206 µs | 11,279 → 11,237 µs | 0 / 0 on both | 1 each |
| 867 + 460, six held voices | 11,202 → 11,124 µs | 11,192 → 11,147 µs | 0 / 0 on both | 1 each |

Each DAC capture is byte-identical to the corresponding parent capture,
with 2,004 / 2,005 independently checked edges. The host comparison
`S1_VOICE_CHECK_SOURCE="$PWD/docs/engineering-delivery/s1-combined-20261202/control-route-state-check.c"`
with `run-moving-voice-check.sh` exercises 869 active generic polyphonic
blocks with live mode, route, keytracking, waveform, semitone and sustain
edits. Exact PCM and dynamic voice state match (except declared scratch):
`839f25553b89a520b0b71dcf679cc7061cbdf8ddd8afd72c5c257e9c5b58a166`.

A separate guard-off **diagnostic**, never production code, checked the
Elite phase-0 8.5 s replay. At six voices 867+460 went from 11,725 to
11,582 µs, one firmware xrun to zero, and two bad DMA edges to zero.
Both raw captures match through frame 238,079, up to the failed
baseline refill. At 12 voices 607+518 both guard-off runs were
dropout-free and byte-identical; their peak moved 11,302 → 11,364 µs.
Do not treat the diagnostic-only settings or one short passing case as
a substitute for the ordinary release gate.

## Newly added hardest-pair 12-voice case

The existing six-voice test does **not** cover 867+460 at 12 voices.
The paired fixture now includes the unsuffixed case for both boards.
On the unchanged production configuration, at phase 0 over 8.5 s:

| 867 + 460, 12 held voices | Peak | Firmware xruns | Failed DMA edges | Guard |
| --- | ---: | ---: | ---: | ---: |
| Elite | 13,523 µs | 176 | 351 | 1 |
| Pro | 13,563 µs | 176 | 351 | 1 |

Previous Elite checkpoint: 13,584 µs, same 176 xruns and failed edges.
Do not evaluate waveform nulls across incomplete buffers. This harder
fixture is a release blocker, not proof either is worst among all 906
presets. The existing 10,909 µs target and no-guard conditions are not
met; no hardware writes, merge or nightly publication.

The prototype letting the peer render an exact private upper voice
span while it waited for the other mix produced 320 handoffs in the
short 607+518 run but no peak benefit (11,285 µs, same PCM). It was not
included. The harder 12-voice run shows that scheduling a waiting peer
alone will not address the full load.

## Plain oscillator pair specialization

The exact preset pack confirms band-limiting is off for all four test
patches (607, 518, 867 and 460). The generic oscillator was still
decoding adjacent plain waveform shapes twice for every oscillator
sample. Select the adjacent forms together and share the triangle/square
threshold. Keep the original amplitude interpolation and the entire
band-limited path. The probe does not change control cadence, voice count,
effects or guard behavior.

Run the same host state/PCM test as above with
`S1_TEST_PLAIN_MORPH=1` to also compare 1,782,000 plain waveform outputs
bit-for-bit, including wrap, waveform threshold edges, and exact morph
endpoints. The 869 live generic blocks retain the same host PCM/state hash.

Native copied-code audit independently decoded 6,997 relative transfers
on each board. Permanent copied code is 51,124 B, leaving 76 B.
App flash free is 1,820 / 1,828 B and the pool margin stays 688 B
above the 8 KiB reserve. No change to DMA buffering.

| Fixture | Elite peak before → after | Pro peak before → after | Candidate firmware xruns (Elite / Pro) | Candidate bad DMA edges (Elite / Pro) |
| --- | ---: | ---: | ---: | ---: |
| 607 + 518, 12 voices, 24 s, +5 ms | 11,206 → 11,025 µs | 11,237 → 11,004 µs | 0 / 0 | 0 / 0 |
| 867 + 460, six voices, 24 s, +5 ms | 11,124 → 11,105 µs | 11,147 → 11,034 µs | 0 / 0 | 0 / 0 |
| 867 + 460, 12 voices, 8.5 s, phase 0 | 13,523 → 13,249 µs | 13,563 → 13,254 µs | 176 / 176 | 351 / 351 |

Every run still triggered the unchanged guard once. The longer
candidate replays independently checked 2,004 / 2,005 refills per board.
For each long scene the two board captures match one another, but their
hashes do not match the previous guarded captures. Do not equate exact
DSP math with measured whole-arrangement output parity at an overloaded
guard threshold. Phase-zero Elite 607 + 518 is bit-identical end to end
to the parent (8.5 s, 11,158 → 11,003 µs, no bad refills). The hardest
pair remains more than 2.3 ms away from the render target. Treat this
as an optimization checkpoint, not a release candidate.

For the +5 ms Elite 607 + 518 pair of 8.5 s strict runs, both checked 668
refills without failure and matched through DAC frame 169,424. First PCM
difference was frame 169,425 (about 4,553 ms). Separate passive observation
with the same inputs put first guard activation at 4,530 ms before the
change, and 4,658 ms after it. This supports a guard-timing explanation
for that case. These observations do not make a guarded playback result
equivalent to full-quality, unguarded playback.
