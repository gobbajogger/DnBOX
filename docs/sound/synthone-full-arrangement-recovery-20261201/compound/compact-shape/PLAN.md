# Shared phase BLEP compaction — unverified source proposal

Baseline is native shape candidate `c1177990`; the full immutable commit and input hash are recorded in `identities.json`. The parent has frozen full-arrangement replays. This task is source preparation only: no tests, builds, microprobes or replays are authorized here yet.

## Aim

Retain the pure-triangle early return and direct pulse-to-saw path. Recover native flash space by expressing the common phase BLEP once and making both branches consume it. The current native candidate has two phase-BLEP bodies because its k2 specialization duplicates the general loop's correction. The original native loop already hoisted repeated phase BLEP calculations; source evaluation counts alone are not evidence of a speed improvement.

## Proposed source change

1. Extend the file-local always-inline `shape` helper with an explicit phase correction argument. Use it only where the existing `bl` branch used `blep(t, dt)`.
2. Preserve the triangle early return exactly.
3. Compute `b = blep(t, dt)` once immediately after that return, and use it in the existing k2 specialization and the fallback loop's shape calls.
4. Pass zero to the two non-bandlimited helper calls. They keep `bl == 0`, so their arithmetic is unchanged.

No runtime state, ABI exposed outside this source file, oscillator stepping, shape-selection conversion, pulse wrapping, waveform expression or final morph expression changes. The fraction-one blend remains explicit. Raw `k/f/t/dt` outputs are a required contract, not a verified claim for this proposal.

## Code-generation hypothesis and risks

Both branch paths now use the same dominating SSA phase-BLEP value. This should remove at least one duplicated correction body from native output; no byte-saving estimate is treated as evidence. The k2 pulse correction and direct final blend remain, so it still avoids the fallback array/second loop iteration. The pure triangle branch remains before the common correction.

LLVM may still duplicate or speculate the common correction, change branch prediction layout, or increase register pressure by extending the correction's lifetime. Explicitly check that triangle still returns before division, k2 retains conditional BLEP edge divisions, and shape_morph stack usage does not grow. Confirm actual code-size recovery rather than assuming the source simplification survives code generation.

Moving the triangle branch into inline morph_body is deliberately deferred: it could remove helper overhead on the triangle but expands callers and changes more code layout, which is less targeted for the current flash recovery goal.

## Verification after parent grants compute

1. Run the existing raw-bit primitive comparison against both c1177990 and the original pre-shape placement baseline, including NaN payloads, infinities, signed zero, negative dt, all shape branches and nextafter boundaries.
2. Run the existing integrated DSP PCM/state/arena trace comparison.
3. Native build both models and require all size, relocation and permanent/lease audits to pass. Record actual instruction bodies and stack frame sizes.
4. Rerun linked native primitive and engine proofs, retaining the ordinary finite fraction-one counterexample.
5. Only if size and code-generation gates are useful, run matched full arrangement scenes after the current frozen pair completes. Both timing and guard/xrun limits remain unchanged.

No host or native verification has run for this proposal.
