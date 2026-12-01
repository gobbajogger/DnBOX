# Guard revision verification result

**Focused selection PASS. Host/preprocessing window released.** No native build, native execution, full guest or repeated PCM corpus was run.

## Frozen identities

| Artifact | SHA-256 |
|---|---|
| Guarded `candidate/s1c.c` | `682c09fa34d6d63c28cdce4796277c11fea3483272a3be1c27b6a388be7043ee` |
| Incremental old shared candidate → guarded revision, `candidate.patch` | `d48114dff1b14fb439eb2bbdc2d0375bab4414baa5bfa8f5b239b7ae623f56a7` |
| Retained FMAC e215 → guarded revision, `fmac-candidate.patch` | `37d78e39b2becad903a538d897c2193ce427749c5384c57fa4f63f9ffad72263` |
| Frozen preparation, `identities.json` | `2859c7e78694c65a0179e13082a0d7391efb1f4476a0e51f896f8708a9f6b202` |
| `selection-verification-01/receipt.json` | `6b96998f13d7ad4d5409f31224e29faea34ed588858d597621b0b4cbd5efba47` |

The old source in `shared-control-recovery/candidate/s1c.c` remains SHA-256 `7825da6971152576656eee6f19898c1abe8c1d1cb2fe16ff5702abcd27a7cb8a`. Candidate and test inputs were unchanged during verification.

## Results

`python3 shared-control-guard-recovery/check-selection.py` exited 0 with status `FOCUSED_SELECTION_PASS_NO_NATIVE_IMAGES_BUILT`.

- All 96 combinations of host/native, outline, steady, SRAM setup, inline dispatch and GENERIC_XIP absent/0/1 passed actual extracted declaration/call preprocessing and syntax checks.
- Thirteen rows select sharing: the one permitted native configuration and twelve host configurations with the original outline/steady flags enabled. All 47 excluded native rows select the original FMAC inline controls and calls.
- Defining `DNBOX_S1_GENERIC_XIP` to zero excludes native sharing, matching the presence-based section macro.
- Selected code in every enabled row matches the old shared candidate; every disabled row matches original FMAC. The test uses actual extracted directives and call sites, with a small empty arithmetic stub for syntax checking.
- Four old-source negative controls were rejected for the exact named error: the old source incorrectly retained its shared helper with SETUP_SRAM off, INLINE_DISPATCH off, GENERIC_XIP=0 and GENERIC_XIP=1. No compile error was counted as a valid rejection.
- The common arithmetic source, prepared late-fold/KR16 postlude and original caller mono/filter captures are unchanged.

## Complete default selected-source identity

The exact production flag file remains SHA-256 `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc`. Its selected declaration/call fragments match the old candidate and pass syntax checking.

The host preprocessor also processed both complete sources, first with the pinned native command's define/include inputs plus explicit PI32, then with the prior host proof's inputs. The full whitespace-normalized outputs are identical in each pair:

| Selected configuration | Identical normalized output SHA-256 |
|---|---|
| Native default 033e defines/includes plus explicit PI32 | `e651dce09dd7f505f7975e5c94e0c4fe543d54675aad074a1f519ab56b799ac6` |
| Prior host semantic-proof configuration | `8801e8e85f486634912b22dc58415554da51f6327a07de9d64dce803f4f86ea3` |

This establishes the revision's unchanged selected source under the previously proved host configuration. The old host result remains in `shared-control-recovery/host-verification-01/host-receipt.json`, SHA-256 `1ed199e429529e2e9367b9bb3c75fa853fc75334d358af85533ba0e278b2fb26`. It is not relabeled as a new native proof.

The matrix does not assert that complete alternate native images build: independent preprocessor requirements can forbid some combinations. The complete-source identity check uses a host preprocessor, not native code generation. Root/BM/DSP own the final source freeze, native closure/parity and strict performance decision. No performance or zero-dropout claim follows from this guard verification.

There were no test failures. The earlier patch-context application failure, which changed no source bytes, is separately preserved in `patch-attempt-01.json`.
