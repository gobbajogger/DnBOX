# Generic batch: test plan before implementation

Baseline compact source SHA-256 is `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76`. This experiment changes batching only. No shared control cache, phaser update or phase-floor update is part of it.

The parent authorized source/test preparation while another agent owns native compute. Tests are prepared first but must not execute until the parent grants a host window. No verification claim is made before that grant.

## Breaks the tests must catch

1. Retaining one generic function entry per voice instead of batching: an actual six-voice, one-frame generic `s1c_render` must enter the generic body once. The original baseline must fail this cost requirement with six entries. This is a function-entry witness, not a native cycle measurement.
2. Changing scalar output to `+0 + result`: direct scalar mode must preserve the actual generic leaf's signed-zero/raw result and complete state. A constructed all-zero/signed-zero case is included; baseline must confirm the expected negative-zero witness before relying on its literal assertion.
3. Reordering additions or discarding initial sum: sum mode compares exact float bits and state against the original increasing-voice loop for nonzero and signed-zero initial sums.
4. Zeroing inactive worker slots or applying serial root filtering to workers: prefilled term slots include negative zero and NaN payload sentinels. Only voices satisfying the original mode predicate may overwrite them. All other slots must retain their raw bits.
5. Updating voices on a common control phase: directed voices have staggered countdowns, attack/decay/release/clear envelope modes, gates and previous gates. All voice and engine bytes are compared.
6. Broadening or changing control evaluation: raw negative/fractional controls and fractional MONO are tested. A zero-count batch with NaN/Inf controls must leave the input sum, terms and state unchanged; existing real zero-length render cases remain in the integration corpus.
7. Changing prepared paths or worker rollback: retain the existing 906 factory+INIT short-smoke corpus and six-voice/two-owner directed integration with full, partial, failed and declined publication, output aliases, both BLE modes, release/mono transitions and live delay retiming.

## Procedure after grant

- Compile/run baseline first. Record its public-render cost failure as the expected red witness. A compile error or unexpected semantic failure does not count as that witness.
- Compile/run candidate with the same host flags and dependencies. Require the cost witness to pass and every serialized output/state/arena byte to match.
- Record actual command arrays, exit codes, source hashes and output hashes. Keep any mismatch or uncovered signed-zero setup visible; do not relax semantic checks to obtain a pass.
- Native size/closure/disassembly, native equivalence and strict full-arrangement timing are separate later gates. The host grant does not authorize them.

Only the generic body entry receives a private host counter for the cost witness. Production source contains no counters or test flags. The semantic candidate calls the actual new generic batch body; the reference executes the actual original generic leaf in the original loop order.
