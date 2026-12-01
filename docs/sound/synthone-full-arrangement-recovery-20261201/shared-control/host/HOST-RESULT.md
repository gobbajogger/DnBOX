# Shared control body: host result

**HOST PASS; native fit and performance are untested.** This result supersedes the execution-pending status in the frozen preparation README. All compiler/test processes exited and the exclusive host window was released to root.

Baseline: retained FMAC `e21542a9626c6d1c564fac52948190feb90ffe9d`, source SHA-256 `6e10c78c67aa9cd976058e4a3204114922730c97f979e223f98d2851869ae275`.

Candidate source SHA-256: `7825da6971152576656eee6f19898c1abe8c1d1cb2fe16ff5702abcd27a7cb8a`.

Patch SHA-256: `6cff14d205b7f6ff84759e29055e7d1ac8f6978069fb02b6cae8b18473365483`.

The source, fixtures and checker remained unchanged throughout verification. There were no setup failures or unexpected mismatches. Existing host warnings about ignored native `minsize` attributes remain in the compile logs; no code-size or timing inference is made from this compiler.

## Baseline validation first

`python3 shared-control-recovery/check.py --baseline-only` exited 0. The unmodified baseline passed original held/expired countdown checks, the literal mixed nine-entry schedule, raw MONO comparison and captured-filter checks, both envelope-order literals, all seven prepared late-fold/KR16 admission cases, and the full integration corpus including its negative-zero scalar fixture.

All five deliberate real-code mutations compiled and were rejected for their specified reasons:

| Mutation | Exit | Required observed failure |
|---|---:|---|
| Control threshold `<=0` changed to `<=1` | 14 | Wrong mixed control schedule: 10 entries instead of 9 |
| Raw MONO comparison replaced by integer truncation | 15 | Raw MONO must use the original positive comparison |
| Prepared control body invoked as generic | 15 | Wrong captured control arguments/mode |
| Control tick moved before envelope updates | 15 | Controls did not observe the advanced filter envelope |
| Prepared late-fold/KR16 postlude moved before control update | 16 | Late-fold did not follow fresh coefficients and envelope |

Baseline receipt: `host-verification-01/baseline-receipt.json`, SHA-256 `fecb8129e6407938e45726254c8e20e23d13d19d9d5112e8d7372b7ce845b2b2`, status `BASELINE_PASS_ALL_NAMED_MUTANTS_REJECTED`.

## Actual paired comparison

`python3 shared-control-recovery/check.py` exited 0. Comparisons used raw output bytes with no floating-point tolerance or NaN normalization. State comparisons normalize external pointer addresses as in the inherited harness; all other recorded state and arena bytes are compared.

| Comparison | Bytes per side | Identical SHA-256 |
|---|---:|---|
| Original control scope | 118,848 | `a1a621089214024ddd08ba84fd66b7f98de446c774e7a5529b3d06f995bdb814` |
| Directed generic/prepared modes, captures, envelopes and late-fold/KR16 | 275,928 | `c8c55ed680242d06ef31d34c8c0c7f66978dd9a937cc1ccca9bf94e386f01126` |
| Full PCM/state/arena corpus | 10,090,504 | `f258a9b3018c45c55d70e5d099b81051b2f197d097a36b57ff71695385e59a59` |
| Small fallback check with OUTLINE_KR/LATE_FOLD/KR16 disabled | 174,568 | `fd257041ab2fc96ecabe0634dedd7a4c5c57020f57abe950ec78ea6d37c50f21` |

The full corpus includes 906 factory programs plus INIT, both owners, BLE states, mixed countdowns/gates/releases, raw and fractional controls, scalar negative zero, zero-length ranges, active/inactive terms, output aliasing, delay retiming and complete/partial/no-publication/failed worker paths. All directed tests are included in that full trace as well as their separate comparison.

Host receipt: `host-verification-01/host-receipt.json`, SHA-256 `1ed199e429529e2e9367b9bb3c75fa853fc75334d358af85533ba0e278b2fb26`, status `HOST_PASS_NATIVE_UNTESTED`. Exact compiler commands, flags, logs, trace paths and input hashes are preserved there. Frozen input manifest: `identities.json`, SHA-256 `35451682b98439f89461a79744bd585ca2aa6545333306cf47f132807523d68f`.

## Remaining gates

Root owns both-model native fit and protected-section audit, checking that LTO emits one shared body; generic/prepared frame and nested tick-stack accounting; actual linked parity; and matched strict arrangement timing. This is an image-space experiment, not a verified speed optimization. No claim of zero dropouts follows from host parity.
