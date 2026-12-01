# Shared controls plus all-mode generic batching: test-first plan

Status: source/test preparation only. Do not compile or execute until root grants the serialized host window.

## Exact starting point and edit boundary

Start from guarded shared-control source SHA-256 `682c09fa34d6d63c28cdce4796277c11fea3483272a3be1c27b6a388be7043ee`. Retain its FMAC expressions, phase-increment guard, shared-control mode/placement guard and prepared late-fold/KR16 ordering. Port only the prior all-mode batching diff from `generic-batch-recovery/candidate.patch` (SHA-256 `d507148446b4ff53fe592c3ca504224635f0e3e79751ff82df71df7b73ad6607`); never replace current source with the old complete file.

The existing generic body becomes one count/mode loop with arguments `(s, first_voice, span, terms, sum)`. The original scalar path returns the actual leaf directly. Sum mode adds active voices in increasing order to the supplied sum. Worker term mode stores only active voices and preserves inactive slots. Serial root filtering is enabled only where the original loop tested `root != -1`; negative roots other than -1 remain eligible. Stage activity is `stage != 0`, including negative values. Prepared paths and worker publication/rollback stay unchanged.

This is the original batching design, not a new cache, template or arithmetic specialization. Native five-argument ABI, body uniqueness, closure, frame/code growth and full-scene performance remain separate gates. Sharing recovered space in an earlier native experiment, but combined fit is not assumed.

## Fixtures authored before the port

1. Retain the original 70 direct range cases and the later ten negative-stage cases. Add ten root-below-minus-one cases. The ninety cases cover scalar/sum/store modes, nonzero and negative-zero incoming sums, dense/sparse voices, scalar calls on inactive voices, raw controls, zero-count ranges and independent countdown/gate/envelope states.
2. Add literal per-voice kernel-entry masks for the direct cases. Normal routes expect `[63,62,62,4,2]`; sparse stage/root routes expect `[53,48,52,4,2]`; negative-stage routes expect `[47,42,46,4,2]`; zero-count routes expect all zero. Roots -2 retain the normal mask. These checks observe actual kernel entry, not the new loop's computed predicate. Counters exist only in private host copies.
3. Preserve the literal negative-zero scalar fixture. The unchanged baseline must first produce `0x80000000` on all four original scalar checks. Additional empty-range sum words (+0, -0, finite values, infinities and a NaN payload) must return their exact incoming bits, leave terms untouched and leave full engine state unchanged despite invalid controls.
4. Exercise the actual committed `split_upper` body with sentinel-filled slots, an inactive upper voice, a negative-stage/root=-1 upper voice and a root=-2 upper voice. Check the inactive term words remain unchanged, active negative-stage/root voices execute on all sixteen frames, and ready/publication state remains as expected. Retain the full existing public worker partial/no-publication/failing-launch rollback corpus.
5. Retain all latest shared-control fixtures: raw/fractional/NaN MONO, original mono/filter capture before envelopes, prepared versus generic mode, literal mixed-countdown schedule, attack-to-decay transitions, seven late-fold/KR16 admission/rejection cases and complete state comparison. A test-only scalar adapter calls the real two-argument baseline leaf or the real five-argument candidate scalar mode.
6. Reuse the complete 906 factory programs plus INIT, both owners, BLE, output-alias, delay-retiming, release and worker fallback corpus. Compare raw PCM, normalized complete engine state, effect arenas, term sentinels and control logs byte for byte. No tolerances or NaN normalization.
7. Preserve the original cost witness: a public six-voice/one-frame generic render must fail the one-entry requirement on the unchanged baseline with six entries and exit 10, then pass with one entry on the candidate. The PCM/state output of that witness must also match. This is function-entry evidence only, not a native timing claim.

## Execution order after grant

Run `check.py --baseline-only` first. Validate the ninety range fixtures, empty-range and actual worker-slot assertions, latest shared-control cases, full corpus, and expected six-entry cost failure. A compile/setup failure is not an expected red result. Preserve and report unexpected failures before editing source.

Then compile the actual candidate once with the same flags/dependencies, run the same scope/shared/range/full/cost selections and compare their output bytes. Record command arrays, logs, exits and input/output hashes. Source assertions also ensure that the entire math/control prefix preceding `voice_run_generic`, the worker publication suffix and the existing guarded helper remain unchanged by the port.

Do not rerun the already-proved placement matrix merely to repeat unchanged guard logic. Native owners must explicitly check the fifth float argument at all call sites, raw scalar and initial-sum behavior, one batch body without LTO specializations, protected placement/indirect entry rules, frame/stack, image fit and linked full-state parity. Root will evaluate the combined candidate against retained FMAC in strict scene timing; no standalone sharing speed claim is made.
