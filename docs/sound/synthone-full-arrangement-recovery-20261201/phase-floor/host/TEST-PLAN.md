# Independent phase-floor host verification plan

This plan is written before the host harness and before any execution. Candidate source and patch remain owned by the DSP author and unchanged.

## Inputs and contract

- Reference engine: compact `s1c.c`, SHA-256 `038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76`.
- Candidate engine: `../s1c.c`, SHA-256 `36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1`.
- Candidate patch: SHA-256 `bf8138b120975d9b445d903504a5f6f1d08c2cfb08c4f647cb6237a463f235f6`.
- Integration uses **the same** combined phaser `s1u.c`, SHA-256 `8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f`, for reference and candidate. Only engine `s1c.c` varies.
- Use the pinned `033e7b05…` extra flags and the actual recorded native DSP base definitions, with strict host `-fno-fast-math -ffp-contract=off`. Record every actual command and effective native-floor macro. Test both `DNBOX_DIAG_S1_NATIVE_FLOOR=1` and `=0`.

The output contract is the final unsigned Q32 increment of actual `ph_inc` and actual `prepared_phase_inc`. Also compare the existing integer-based `fm_floorf` and host `fm_floor_whole` outputs directly. The known internal difference at negative zero is accepted only as exactly `+0` versus `-0`; phase outputs must still be bit-identical. All other tested floor outputs must match exactly. Host floor is the existing builtin path, not proof of the PI32 opcode.

## Defined numeric inputs

Never execute an original float-to-int conversion outside its defined domain. Compare finite binary32 inputs with magnitude strictly below `2^31`, plus exactly `-2^31`. Cover both signed zeros; subnormal and minimum-normal edges; neighbors of every power-of-two boundary through `2^31`; integer neighbors; every admitted exponent with fixed and seeded mantissas; a deterministic raw finite corpus; and every mantissa in the signed `[0.5,1]` phase bins. The original scale `2147483520.0f` is retained, including tiny negative inputs whose wrapped fraction can round to one.

Use separately compiled copies of the actual engine and actual shared headers, retaining only exported test wrappers through section garbage collection. Compare normal outputs first against the reference, without reimplementing the conversion as the behavioral oracle. Enable nonrecovering UBSan for primitive tests.

## Routing and call-count witness

Create separate instrumented test wrappers which include the real math headers before the engine and replace only floor call names with spies. Ordinary witness mode increments call counters then delegates to the unchanged actual helper. Compare instrumented and ordinary outputs on defined inputs.

Safe routing mode calls `longjmp` on entry to either floor spy, before executing a floor conversion or returning to the final Q32 conversion. Thus arbitrary excluded words, including NaN/Inf and finite out-of-range values, can verify the actual engine's routing without evaluating the unsupported original conversion. Record the exact raw argument reaching the spy. The independent expected domain is decoded by sign/exponent/magnitude rather than copying the candidate's unsigned-shift expression.

For the enabled candidate, admitted generic inputs should call `fm_floor_whole` once and not `fm_floorf`; the original generic path calls `fm_floorf`. Both enabled prepared paths already use the whole-floor helper on admitted inputs. The disabled candidate and reference must retain their original generic and prepared routing. Counts are source-level witnesses, not native instruction or timing results.

## Negative controls

Require a baseline self-comparison and two normal-completing mismatches:

1. A temporary candidate whose generic Q32 shift is zero instead of one must fail a finite fractional case. This mutant never requires an unsupported conversion.
2. A temporary candidate whose guard includes the `2^31` magnitude boundary must fail the safe routing oracle. The spy intercepts before any undefined conversion.

## Engine integration

Reuse the already validated engine driver and flag setup, compiling reference and candidate with the identical combined phaser translation unit. Compare serialized PCM, state and buffers under both native-floor flag states. Record exact source paths/hashes in each command. This inherited integration driver has 17 frames per 906 presets plus INIT and directed owner/worker/envelope/delay cases; it normalizes documented pointers to zero and models workers synchronously. Do not describe it as sustained full-bank or native dual-core evidence.

## Execution and reporting

No host compiler, large test, native compiler or guest runs until root releases the exclusive benchmark window. Preserve failed attempts and first mismatches; do not change candidate or reference arithmetic to make tests pass. Freeze commands, source snapshots, source/receipt hashes and coverage counts. Native fit, relative-transfer closure, target math and full-scene performance remain later gates.
