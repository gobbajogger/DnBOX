# Shared controls plus all-mode batching: host result

**HOST PASS; native ABI, fit and timing remain untested for this combined candidate.** All host processes exited and the exclusive compute window was released to root. This result supersedes the execution-pending status in the frozen preparation README.

## Frozen inputs

- Guarded shared-control baseline source: `682c09fa34d6d63c28cdce4796277c11fea3483272a3be1c27b6a388be7043ee`.
- Combined candidate source: `c2e1516b4bf6f121027217477583f202b286a47c8fb92971b75d0f6be2736e74`.
- Incremental batching patch: `33e9a0532b45af961260cc4a9461c7f6f29b004ff2487eca56dc52bec48d6261`.
- Retained FMAC e215 → combined patch: `5d2f0fc2be0696a9eea5bc1186c3e0fd1b29d935cf7f92ea539373843c3048e5`.
- Frozen manifest `identities.json`: `5453c740e839de58a48232abcf2e974045f09a40efe6478a4918c6a7dfd4f686`.

Source, fixtures and driver were unchanged throughout verification. There were no setup failures, semantic mismatches or production edits. Existing host warnings about ignored native attributes are preserved in the compile logs and provide no native code-size evidence.

## Baseline validation and deliberate rejection

`python3 shared-control-batch-recovery/check.py --baseline-only` exited 0. The baseline independently passed:

- Ninety direct ranges and literal per-voice visit masks, including inactive scalar calls, negative stages, root=-1 filtering and active root=-2.
- All four original scalar negative-zero assertions (`0x80000000`).
- Empty ranges with signed-zero, finite, infinite and NaN incoming sums, invalid controls, unchanged term sentinels and unchanged engine state.
- Actual two-tile `split_upper` sentinel checks, including an inactive slot and negative-stage/root voices that remain active.
- Original control cadence/capture cases and latest prepared/generic envelope and late-fold/KR16 checks.
- Full factory/INIT, PCM/state/arena, worker fallback, alias and delay-retiming corpus.

The public six-voice/one-frame cost requirement then rejected the unchanged baseline exactly as intended: six generic-body entries, exit 10. This is the preserved deliberate rejection witness for the batching change, not a setup failure.

Baseline receipt: `host-verification-01/baseline-receipt.json`, SHA-256 `08c52c1b14051635578c21aad9631204bed5b6f138d8d751a3e41cb08ed5cb0b`, status `BASELINE_SEMANTICS_PASS_EXPECTED_SIX_ENTRY_COST_FAILURE`.

## Actual candidate comparison

`python3 shared-control-batch-recovery/check.py` exited 0. Every paired output is byte-identical, with no tolerance or NaN canonicalization. Full engine-state serialization normalizes external pointer addresses as in the inherited harness; recorded remaining state, voice fields, arenas and term payloads are compared directly.

| Comparison | Bytes per side | Identical SHA-256 |
|---|---:|---|
| Ranges, raw empty sums and actual worker-slot sentinels | 786,608 | `81ec69ad49164cdaa56e43b561fa6172f416315d3884a778a184728b36d3030c` |
| Control scope/cadence | 118,848 | `a1a621089214024ddd08ba84fd66b7f98de446c774e7a5529b3d06f995bdb814` |
| Shared/prepared modes, captures, envelopes and late-fold/KR16 | 275,928 | `c8c55ed680242d06ef31d34c8c0c7f66978dd9a937cc1ccca9bf94e386f01126` |
| Full PCM/state/arena corpus | 10,297,912 | `420f1189d8a9dae437a4625f26a7b27487b5032e33f454e0bd7810340fa9be17` |
| Public one-frame cost witness output/state | 7,476 | `3878a57313ccaffd1f4582f96a76d891d8bb07fc07c4f3dcf4cf86b7da16c41f` |

The candidate cost witness passed with one generic-body entry and exit 0. That reduction is an entry-count observation only; it is not a native cycle or peak-time measurement.

Source assertions also passed for the unchanged complete math/control prefix, committed-worker publication suffix and worker-recovery protocol. The earlier shared-control and placement negative-control receipts remain untouched; they were not relabeled as new batching tests.

Host receipt: `host-verification-01/host-receipt.json`, SHA-256 `b7494f1343bfc18e728215925806e45673562b6f118cc6d66ed598e2cc4642e9`, status `HOST_PASS_NATIVE_UNTESTED`. It preserves the exact command arrays, strict floating-point flags, dependency paths, logs, exits and source/output hashes.

## Remaining decision gates

Root/BM/DSP own both-model combined fit and closure, the actual five-argument native ABI (including the fifth float incoming sum), scalar/sum/store native parity, frame and nested tick-stack inspection, one-body/no-specialization checks and strict matched scene timing against retained FMAC. No native build, probe or full guest ran in this host window. Neither zero dropouts nor an overall performance improvement is established by this result.
