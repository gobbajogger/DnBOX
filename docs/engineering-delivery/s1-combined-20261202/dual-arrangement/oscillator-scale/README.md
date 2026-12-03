# Exact shared oscillator scaling: keep as a small isolated candidate

The next shared candidate is to compute the scale the waveform actually
needs. The existing oscillator first computes binary32 `t =
RN(uint32_phase) * 2^-32` and then multiplies t by four in the triangle
or two in the saw formula. Compute `q = RN(uint32_phase) * 2^-30` (triangle)
or `* 2^-31` (pulse/saw) directly. Compare q with 2 or 1/4 respectively.
All nonzero phases and those power-of-two products are normal binary32
values, so both products preserve the significand from the first rounded
conversion. Keep wave blending, velocity, level, oscillator mix and
phase advancement unchanged. The plain and between-edges band-limited
branches can both use these formulas; at an edge use the original
normalized phase and correction. There is no integrated branch change.

The negative control compared raw phase against 0x80000000. It failed
at 0x7fffffc0 with morph 2^-18: binary32 already rounds the normalized
phase to 0.5 there. The corrected probe keeps the comparison on the
scaled rounded value. Separate exact host comparisons for triangle and
pulse/saw each passed 33,606,744 directed samples (including -0 and
morph 1), then all 4,294,967,296 phase words with an interleaved set of
eight morph values. This does not constitute a native waveform/PCM
or full firmware behavioral pass.

Pi32/r3 isolated codegen (`-O2 -mfprev1 -ffp-contract=off -fno-fast-math`):

| Leaf | Reference bytes | Scaled bytes | FP multiplies |
| --- | ---: | ---: | ---: |
| Triangle morph | 80 | 68 | One fewer |
| Pulse/saw morph | 64 | 58 | One fewer |

Do not extrapolate 12/6 bytes of smaller isolated functions to a whole
link. 6,144 instances per core at 11 modeled emulator ticks each is an
optimistic 23.5 us of arithmetic in the captured oscillator windows
before layout, dispatch, or register effects. The span only applies where
the formula actually ran on the workload. This is additive cleanup,
not the measured mixed-preset timing gap.

Two other shared shortcuts are not worth promoting separately:
- Rewriting generic normalization as an exponent subtraction breaks phase
  zero (0x00000000 -> 0xf0000000). A branch-free correction passed all
  2^32 phases but uses four integer instructions after UTOF versus the
  original constant plus one float multiply. The conditional form adds
  a branch. No candidate firmware change.
- Caching the existing rounded `1-kbal` has only 11.733 us/core of
  subtraction charge (3,072 repeats) in both profiled Pro mixed and
  authored loads; before cache loading and initialisation. It requires
  a fresh per-voice value at every successful control refresh (not a
  lane-global cache), 48 B for two six-voice lanes plus worker storage,
  before any further link/ABI costs. Don't reorder the gain multiplies.

Reproduction: sh run.sh; pass `exhaustive` as its first argument for
every phase. The codegen receipt is isolated, not a replay. No new
DMA, dropout, flash fit or timing evidence on either board.
