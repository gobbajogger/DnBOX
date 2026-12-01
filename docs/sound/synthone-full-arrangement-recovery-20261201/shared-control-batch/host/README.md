# Guarded shared controls plus original all-mode batching

**Source and tests prepared; no compilation or execution has occurred for this candidate.** Root/BM own native builds and guests; the host driver waits for an explicit window.

## Source lineage and scope

Baseline is the guarded shared-control source `682c09fa34d6d63c28cdce4796277c11fea3483272a3be1c27b6a388be7043ee`. Exactly the five hunks from the previously host-proved `generic-batch-recovery/candidate.patch` were applied by unique, exact context without fuzz. `port-receipt.json` records every matched hunk. The old full source was not copied over the baseline.

The only production changes are the original batch body and its scalar, committed upper-worker, lower-prefill and poly-serial call sites. One function accepts `(s, first_voice, span, terms, sum)`; the low span byte is count, with separate scalar/root-filter flags. Scalar returns the leaf value directly. Sum retains ordered additions to the incoming float. Terms stores only stage-active slots, including negative stages, without clearing inactive bytes. Root filtering remains confined to the original serial root-filtered loop and tests equality with -1. Prepared dispatch and publication/rollback code remain unchanged.

The complete preceding math/control source—including retained FMAC expressions, guarded phase increment, shared control mode/placement guard and prepared late-fold/KR16 postlude—is untouched. No control cache, template specialization, phaser change or arithmetic approximation is added.

`candidate.patch` is guarded shared source → combined candidate. `fmac-candidate.patch` is retained FMAC e215 → combined candidate and includes the previously reviewed guarded shared-body changes.

## Prepared proof

`TEST-PLAN.md` and fixtures were written before the source port; `test-first-receipt.json` records their hashes. The host harness combines the original range tests with the latest shared-control fixtures and full integration corpus. Additions are literal per-voice entry masks for ninety direct range cases, raw empty-range initial sums, and actual committed-worker inactive-slot sentinels with negative-stage/root voices.

After a host grant:

```sh
python3 shared-control-batch-recovery/check.py --baseline-only
python3 shared-control-batch-recovery/check.py
```

The baseline must first pass its signed-zero, range, worker, mode and ordering fixtures plus full PCM/state/arena corpus, then fail the public one-entry requirement with exactly six generic-body entries (exit 10). The candidate must produce one entry and match all semantic output bytes, including that cost witness. A function-entry reduction is not a native timing measurement. Private counters/hooks are absent from production source.

The earlier all-mode batch alone grew the native app by 364 bytes and failed fit. Shared controls recovered space in their separate native experiment, but neither fact proves this combination fits or improves peak time. Current candidate fit and timing are unknown.

## Required native gates

Check the actual **five-argument ABI** at every call site: engine, voice, packed span, term pointer and fifth float incoming sum, including its stack/register passing and caller cleanup. Linked probes must cover scalar raw negative zero, nonzero/negative-zero initial sums, empty counts with raw sum payloads, ordered range accumulation and worker terms with inactive sentinels. Do not infer the ABI from host execution.

Verify one generic batch body and one shared control body with no new LTO specializations, both-model protected closure and fit, generic frame/nested tick stack, linked PCM/state parity and strict matched scenes against retained FMAC. Root evaluates the combined result; there is no standalone sharing speed claim.

All previous experiments and root/retained worktrees remain unchanged. Native build/probe/guest ownership remains outside this directory.
