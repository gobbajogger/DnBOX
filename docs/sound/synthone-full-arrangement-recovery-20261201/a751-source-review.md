# Static comparison: a751 shape and ladder changes versus e733

**No arithmetic mismatch was identified by this source comparison. This is
not a bit-exact validation result.** No host/native test or firmware build was
run. The compared C files are exact Git blobs, identified in
[retrieval-identities.json](retrieval-identities.json).

## What is preserved in the source

| Change | Source finding | Remaining evidence needed |
| --- | --- | --- |
| `shape_morph` | Calls the unchanged `shape` expression for k, then k+1 only when f > 0; uses the same `y += f * (second - y)` interpolation | Native comparison for BLE=1, fractional morph positions and wrap/edge boundaries |
| Plain morph path | Uses the same shape formulas with BLE=0, same position normalization, phase conversion and unsigned phase advance | Release-compiler comparison, including exact endpoints and phase wrap |
| `osc_pair` | Each oscillator retains `(shape * vamp) * volume`; the final `fm_mac_add` and oscillator order match the original | Confirm linked native arithmetic and state, with independently changing oscillator controls |
| Table sine | Under PREPARED_LEAVES, the previous `s1u_sin` wrapper already returned `s1u_sin_inline`; the inline table-read expression is unchanged | Correct macro/configuration pairing and copied-code call closure |
| Ladder inline | Original `s1u_ladder` is a wrapper returning `s1u_ladder_inline`; the inline body is byte-unchanged between headers | Confirm native compilation preserves rounding and state writes when inlined into the generic kernel |

The new oscillator loop computes oscillator-zero amplitude before advancing
oscillator one; the old code advances both phases before computing amplitudes.
The phase fields and amplitude/balance fields are distinct, and the oscillator
helpers do not modify the latter. With the renderer's existing stable-control
assumption, no changed audio arithmetic follows from that scheduling difference.
The new argument arrays also read both controls before entering the loop;
unsynchronized external control mutation is not established or validated here.

## Concrete remaining risks

1. **BLE=1 coverage is absent from the reported scene set.** PR #1029 explicitly
   says its band-limited generic patches were not measured. Its scene-level PCM
   claims therefore do not validate the newly outlined `shape_morph` path across
   its edge conditions. All 907-program equivalence from the lost H29 work is
   unavailable and belongs to a different source anyway.
2. **Inlining and outlining can change generated float instructions without
   changing the C expressions.** The target compiler's contraction/reassociation
   settings, explicit `fm_mac_*` operations, return conventions and generated
   calls must be checked on the actual release recipe. The recovered source
   alone cannot prove target bit identity.
3. **SRAM relocation is a separate correctness obligation.** New
   `S1_GENERIC_CODE`/`S1_GENERIC_ENTRY` macros move generic render helpers and
   `s1u_sin` under the native setup flag. The PR description reports native
   closure audits, but their a751 logs/ELFs are not committed. A fresh audit is
   required before relying on every crossing and supported flag combination.
4. **The full arrangement remains unqualified.** Even the reported latest
   seven-scene table has guarded failures and is different from the required
   four held presets plus the original 518 live-arp case.

The narrow next validation is an independent original-e733/candidate oracle
for raw oscillator outputs/phase and ladder output/state under the actual
release arithmetic flags, followed by the actual copied-code native audit.
Use exact controls, BLE off/on, all shape transitions, phase-wrap and BLEP-edge
neighbors, and both prepared/generic dispatch branches. Source similarity and
the existing plain-shape scene claims are not substitutes for those checks.
