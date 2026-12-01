# Generic batch prototype — host verification passed

This private prototype starts from compact shape source `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76`. It changes only `s1c.c`. It excludes phaser changes, phase-floor changes and all proposed shared-control caches.

The original noinline `voice_run_generic` is replaced by one loop containing the existing always-inline generic kernel. Its private arguments are engine, first voice, count/mode bits, optional term array and incoming sum. The low byte of `span` is the count; `S1_GENERIC_ROOT` selects serial root filtering; `S1_GENERIC_SCALAR` selects the original unfiltered single-leaf return. Scalar mode returns the leaf directly. Store mode leaves inactive slots unchanged. Sum mode retains each ordered addition to the incoming sum.

The generic committed-worker, lower-prefill and poly-serial paths call that range body. Prepared calls retain their existing loops/leaves. The mono path retains its existing condition and calls the same generic body in scalar mode. Alternate existing scalar routes also use scalar mode; no second copy of the generic kernel is intentionally introduced. The compiler must still be checked for cloning or code growth.

## Frozen inputs

- Candidate source: `d2683b3a11b71a2c1ba91eb9ddf910365b64f36282c36eee40614cde1dc5cae9`.
- Patch: `d507148446b4ff53fe592c3ca504224635f0e3e79751ff82df71df7b73ad6607`.
- `identities.json` includes the prepared test and factory-pack hashes.

## Host verification

`TEST-PLAN.md` and the test files were written before the production diff. The parent subsequently granted a serialized host window. The baseline-only check passed its complete semantic corpus, including all four explicit scalar negative-zero assertions (`0x80000000`), and its public six-voice/one-frame entry-count check failed as intended with six generic-body entries (exit code 10).

The subsequent paired run passed. Candidate generic-body entries fell to one in that witness. **9,623,328 bytes** of PCM, normalized complete engine state, effect arenas and directed term outputs match exactly, SHA-256 `d88d976c0b460380ead95454df6038dccab1a0b8f589413b1a1e725918e88708`. No setup, compile or semantic failure occurred, and production source remained unchanged.

Executed commands were `python generic-batch-recovery/check.py --baseline-only` and `python generic-batch-recovery/check.py`. `baseline-receipt.json` preserves the semantic validation and expected cost failure; `host-receipt.json` records actual compile/run commands, exit codes, source identities and exact trace identity. The host receipt SHA-256 is `dd486f22d6e7d854329e641bb573f592914d662b8cbab4e116c25e1b6f03f586`. `identities.json` remains the earlier preparation snapshot.

The original factory/INIT, both-owner, worker-publication, aliasing, BLE, control-transition and delay-retiming integration corpus is retained. Seventy additional direct range cases exercise dense and sparse voices, mismatched root/stage predicates, mixed countdown/envelope/gate states, negative/fractional controls, scalar signed zero, nonzero/signed-zero incoming sums and untouched inactive worker slots containing raw sentinels. Zero-count ranges receive NaN/Inf controls and leave outputs unchanged. All four constructed negative-zero assertions passed independently on both the baseline and candidate.

The runner instruments the real generic-body entry in private host copies; production source has no counter. It records executed command arrays, exit codes and exact trace identity. Function-entry counts are not native cycle evidence.

Native build fit, relocation closure, code-body uniqueness, frame size, native equivalence and strict full-arrangement timing remain required. Five arguments, loop bookkeeping and output-mode dispatch can increase stack and flash or regress the one-voice lower path. No current timing improvement or zero-dropout result is claimed.
