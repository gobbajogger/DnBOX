# Worker-only generic batch: source and proof plan

Base is exact phase-floor commit `271f496044bbb7162da0dc0b20111c51a4375a7c`, with 124 bytes of measured Elite XIP margin. Keep its phase-floor and compact-shape code unchanged. Use the same base's phaser implementation for both sides of later integration proofs.

The parent authorized source/test preparation only while another agent owns host compute. No compiler, host test, native probe or guest may run until the parent grants a window.

## Narrow design

Use one generic kernel body with four private arguments: engine, first voice, count and optional output terms. A NULL terms pointer executes exactly one original scalar leaf and returns its float directly, ignoring count and without checking stage/root. A non-NULL pointer walks count voices, uses the original `stage != 0` predicate, and writes only active terms. Do not introduce a positive-stage test or an ENV_OFF identifier absent from this voice structure. No root checks, incoming sum, output accumulation or mode bits exist in this function.

Only the committed upper worker's generic path uses a multi-voice call. Main/lower loops, mono conditions, fallback paths, prepared leaves and their order stay unchanged. Existing scalar dispatch supplies count zero and NULL terms. The batch return is unused by the worker; no new scalar floating-point addition is permitted.

## Tests prepared before source changes

1. Real public-render cost witness: a fixed six-voice generic scene renders 16 frames through the synchronous real worker harness. The baseline enters its upper generic leaf 80 times (five voices per frame); the candidate must enter the batch 16 times. Main/lower generic entries remain 16, so total entries are 96 versus 32. Require launch and complete 16-frame publication, otherwise the cost witness is invalid. This measures entries, not native cycles.
2. Keep exact scalar negative-zero assertions, scalar execution on inactive voices, existing sum order and nonzero/signed-zero initial sums. The test's scalar wrappers call each version's actual generic entry with its real ABI.
3. Direct worker terms use real candidate batch versus original ordered scalar worker calls. Preserve inactive slots containing signed-zero and NaN-payload sentinels. Active root=-1 and active negative raw stage cases must retain the original nonzero-stage behavior. Zero-count non-NULL output calls must not touch controls, state or terms, even with raw NaN/Inf controls.
4. Retain mixed countdowns, gates and envelope modes, negative/fractional controls and fractional MONO. No shared cache is introduced, so all original per-voice sample operations and order must remain.
5. Retain the full existing 906-factory+INIT short-smoke integration and directed two-owner, six-voice, both-BLE, aliasing, live delay retime, full/partial/failed/declined worker publication and fallback corpus. Compare exact PCM, normalized complete engine state, arenas and term outputs.

## Fit and performance hypothesis

Compared with the rejected all-mode prototype, this removes its root/mode flags, sum argument and accumulation, and the structural main/lower batching changes. The prior +90-byte main-renderer growth is not an exact reclaim prediction: the new four-argument scalar ABI can still add argument setup in its existing call sites. The worker still needs a once-per-frame generic/prepared branch. A pointer-range loop avoids maintaining an index, mode word and floating sum across the kernel. It intentionally retains one kernel body.

The 124-byte margin remains tight. No new native size estimate is treated as a fit result. If fit fails or actual native timing regresses, retain the failure and do not broaden scope to force acceptance.

## Verification after grant

First run baseline-only semantic/cost validation, then exact paired host comparison. Record actual command arrays, input identities, negative-zero validation, untouched sentinels and worker-entry counts. Next require native fit/closure on both models, actual single-body and stack inspection, linked semantic proof (including negative raw stage and zero-count store), then matched strict full arrangements. Prepared scheduling, DMA/guard rules, voices, effects and tails remain unchanged.
