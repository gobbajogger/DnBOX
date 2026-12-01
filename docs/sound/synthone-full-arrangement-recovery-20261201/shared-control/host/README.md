# Shared generic/prepared control body

Status: **source and test preparation only; no host or native execution yet.**

The experiment starts from retained FMAC commit `e21542a9626c6d1c564fac52948190feb90ffe9d`, copied from `fmac-native-source`. The source baseline is SHA-256 `6e10c78c67aa9cd976058e4a3204114922730c97f979e223f98d2851869ae275`. Root and retained worktrees are unchanged.

## Change and purpose

`candidate.patch` replaces two separately compiled copies of the control arithmetic with one protected, noinline `voice_update_shared_controls(s, v, mode, ft)`. Mode is internal: 0 is generic/poly, 1 is generic/mono, and 2 is prepared. The existing source body, including its distinct prepared and generic arithmetic arms, is unchanged. The existing compile-time fallback remains when OUTLINE_KR plus STEADY_VOICE is disabled.

The generic caller still captures `P(MONO) > 0.0f` and `(int)P(FTYPE)` before updating envelopes, and calls the helper only at its original expired-countdown branch. No raw MONO value becomes a packed mode directly. The prepared wrapper calls mode 2/filter 0, then performs its original late-fold admission followed by KR16. No cache, voice loop, persistent state, phaser change, or arithmetic approximation is included.

The purpose is to recover image space for subsequent optimization. The rejected generic-only outline grew the image by 64 bytes and regressed strict scene peaks by 31/37 microseconds. This experiment does not integrate that source or claim its held-frame reduction as a speed improvement. Sharing the prepared arithmetic may recover several hundred bytes, but native fit, specialization, stack use and timing are unmeasured.

## Prepared verification

`TEST-PLAN.md`, `shared-cases.inc`, `exercise.c` and `check.py` were authored before the candidate edit. `test-first-receipt.json` preserves their identities at that point. The fixtures cover all three internal modes, raw/fractional/NaN MONO, original mono/filter capture, held and expired mixed countdowns, envelope transitions, late-fold admission and KR16 ordering. Named real-code mutants exercise cadence, mode, MONO conversion and ordering failures.

After root grants the serialized host window, run from the workspace:

```sh
python3 shared-control-recovery/check.py --baseline-only
python3 shared-control-recovery/check.py
```

The first command must establish the literal fixtures against the unchanged baseline, reject all five mutants for their named reasons, and preserve the baseline full trace. The second compares actual candidate PCM, normalized full state and arenas, using the inherited factory/worker/rollback/alias corpus plus directed tests. An additional small configuration check disables OUTLINE_KR, LATE_FOLD and KR16. There is no timing claim from these host checks.

Native work remains with root, benchmark and DSP owners: both-model fit and SRAM closure, exactly one shared body after LTO, generic/prepared frame and nested tick-stack review, actual linked parity, then matched full-scene timing. Repeated specialized clones or worse strict timing can reject the candidate even if C-level parity passes.

`identities.json` pins the frozen preparation. `RANKED-FINDINGS.md` records the source rationale and existing-capture derivation. The old placement profile is explicitly historical; root is collecting a current FMAC overload-window profile.
