# Generic control outline — host verification passed

This minimal candidate starts from frozen FMAC commit `e21542a9626c6d1c564fac52948190feb90ffe9d`. It adds one protected noinline `voice_update_generic_controls(s,v,mono,ft)` leaf. The leaf delegates to the unchanged always-inline control routine with `prepared=0`.

The call occurs only at the existing generic expired-countdown branch, after the original envelope update. `mono` and `ft` remain captured at their original early positions and are passed as values. Prepared outlining, flag-off paths, countdown cadence, every control expression and state write remain unchanged. There is no batching loop, shared cache, new engine state or second generic kernel.

## Why this experiment

The retained native generic function is 2,696 bytes with a 92-byte frame: 52 bytes of saved registers and 40 bytes of locals. Both model listings report those stack operations. Its control-only work shares that frame with every ordinary sample. The existing prepared control helper demonstrates the available structure and occupies 726 bytes.

Separately allocating registers for generic control work may reduce the ordinary sample's frame or code. It may instead add call overhead, spills, helper code or a larger combined tick stack. No savings estimate is treated as evidence, and no performance credit is assigned. Native closure must verify the new helper and all its calls remain valid in permanent SRAM and zero-delta fallback.

## Frozen source and tests

- Baseline source: `6e10c78c67aa9cd976058e4a3204114922730c97f979e223f98d2851869ae275`.
- Candidate source: `143e35ecfac7a856e1a9167e88cced02d605286b1ebb4dde5b38c932f1b7d898`.
- Patch: `0b47ac2d0b58dc3da9294272a99bf8e953836bd8a83aa5b5a9b269165063628c`.

The test plan and test sources were written before the production edit. The prepared host runner marks the real generic control scope in private test copies. Literal held/expired/mixed-countdown cases check when the control scope executes, its voice order, captured mono/filter arguments and updated filter-envelope value. A private early-threshold mutant must fail that schedule test. Baseline and candidate must then produce identical scope and full PCM/engine/arena/worker traces, including the prior factory, raw-state, signed-zero and worker-fallback corpus. Scope counts must remain equal; they cannot demonstrate reduced native frame cost.

## Host result

After the parent's serialized host grant, `python generic-control-outline-recovery/check.py --baseline-only` validated the baseline schedule and rejected the private early-threshold mutant. The mutant entered controls ten times with counts `[2,2,1,2,2,1]`, versus the required nine and `[2,1,1,2,2,1]`, and exited with the expected code 14. Its failure and actual command are retained in `baseline-receipt.json`.

`python generic-control-outline-recovery/check.py` then passed the paired comparison. Both versions enter controls zero times for the held case, once for the expired case and nine times for each mixed sequence. Voice order, countdown-at-entry, captured mono/filter arguments and post-envelope words match for both owners and all four tested filter types.

- Dedicated control-scope output: **118,560 identical bytes**, SHA-256 `4394462e661c8f938e385ecee11c5cc9e66e07583a74dcb452711d3bb5771ab2`.
- Full PCM/normalized-engine/arena/range/worker trace, including those control cases: **9,814,288 identical bytes**, SHA-256 `df91502931b987e173ae4d3e8f5dbe2bac91be9c9f4e381b3c823b0678343d60`.
- Host receipt: `e87146191e321b79f361aef80c995f838c13a3a966cc25d423c7f0e505763d74`.
- Baseline receipt: `06700860e913f642c1d55e8ca572a40a3f98a811d9342ed4ddd0506d94b72c3b`.

Production source and patch remain unchanged. No rebase onto phaser-cache occurred. GCC emitted the same inherited ignored-`minsize` and `always_inline` attribute warnings for both versions; they are preserved in the logs. The only deliberate failure was the cadence mutant, and no semantic assertion was weakened.

These observations establish host result/schedule equivalence, not speed or frame savings. No native build, probe or guest ran for this candidate. Native fit, frame/combined-stack inspection, helper closure, linked equivalence and strict timing remain separate gates.

A shared runtime-mode control routine for prepared and generic paths is a separate alternative, not part of this patch. It might recover duplicated code but would add branches and alter prepared register allocation, requiring wider proof. The present experiment changes only the generic control boundary.
