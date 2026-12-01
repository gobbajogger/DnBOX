# Worker-only generic batch — host verification passed

This candidate is based on exact phase-floor commit `271f496044bbb7162da0dc0b20111c51a4375a7c`, source SHA-256 `36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1`. The retained native Elite base has 124 bytes of XIP margin.

Only three source areas change: the generic body becomes a scalar/store loop, the existing scalar dispatcher supplies its two extra arguments, and the committed upper worker calls one generic batch per frame when prepared mode is inactive. Main/lower source loops, mono conditions, existing sums, prepared leaves, checkpoint publication and fallback code are untouched. The previous all-mode prototype is not used as the baseline.

The four-argument generic entry uses NULL `terms` for exactly one unfiltered scalar call and returns that leaf directly. A non-NULL pointer walks `count` voices with the original nonzero-stage predicate and writes only active outputs. A zero-count store call executes no voice. The pointer loop advances output slots for inactive voices so their bytes remain untouched. In scalar mode the direct return occurs before either loop pointer advances; there is no NULL pointer arithmetic on that path. No root/mode flags, floating accumulator, control cache or second kernel body is introduced.

## What is removed from the rejected all-mode design

- Root-check and scalar-mode bit handling, including count masking.
- The incoming floating sum and per-voice accumulation branch.
- Main/lower batching branches and rewritten serial loop.
- The fifth argument and its associated ABI handling.

Those are source/control costs, not measured byte savings. The prior all-mode main renderer grew 90 bytes, but this candidate's existing scalar call sites still acquire two zero arguments and can change native layout. The worker retains its generic/prepared branch and the loop keeps a voice-end pointer and terms pointer live across the kernel. It may still exceed 124 bytes of available flash or regress scalar timing. No fit or performance success is assumed.

## Frozen source

- Candidate SHA-256: `4d403be2692b46a653aedc65a962ddb98357770ca36b3e606ebb72a114c6c7dc`.
- Patch SHA-256: `99faab96303a9de8717494e06659d995d51bf7551a959b28dcbd7ae5ba5281b0`.

Tests were prepared before the production patch. The real public-render worker witness requires complete 16-frame publication and targets **80 to 16 upper generic entries**, with 16 main/lower entries retained on both sides. The semantic corpus retains all prior factory/INIT and worker recovery cases and adds explicit negative raw stage coverage to the signed-zero, inactive-slot, mixed-countdown and raw-control cases. Both sides use the base phase-floor checkout's identical dependencies, including its phaser code.

## Host result

The parent granted a serialized host window, and both prepared commands ran: `python worker-batch-recovery/check.py --baseline-only`, followed by `python worker-batch-recovery/check.py`. The baseline semantic corpus passed, including its four explicit scalar negative-zero assertions. Its validated worker witness then failed the new entry-count requirement as intended (exit 10): one launch, 16 published frames, 80 worker entries plus 16 main entries.

The candidate passes with one launch, 16 published frames, **16 worker entries plus the unchanged 16 main entries**. The complete **9,695,728-byte** PCM/normalized-engine/arena/term trace matches exactly, SHA-256 `570871f6e676f7d1c4a16f40aeb6fe832de9fe886f14ed6052f41a62b9029506`. Eighty directed range cases include the negative raw stage and inactive-sentinel cases. Both versions pass all four literal negative-zero assertions. All prior factory/INIT and worker publication/fallback cases remain in the same trace.

No setup, compiler or semantic failure occurred. The candidate source and patch remained unchanged, and the comparison stayed on exact phase-floor source; it was not rebased onto FMAC. The host receipt is `host-receipt.json`, SHA-256 `db6089c3622c8a42f60e8af4a1a2d4024935c77274dd7153e6c0c65c28dd1f6c`. Baseline validation and the expected cost failure are preserved in `baseline-receipt.json`, SHA-256 `2240c6c36e556ba75e643c32f57c2a02cb27a6809cdc7a9419abd190fb14e57e`.

These are host function-entry and exact-result observations. Native build fit/closure/frame inspection, linked equivalence and full-arrangement timing remain unverified for this candidate and require separate serialized grants. The 124-byte flash margin remains a real unresolved fit constraint.
