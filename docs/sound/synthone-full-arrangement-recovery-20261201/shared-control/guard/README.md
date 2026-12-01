# Guarded shared-control experiment

This revision addresses the native placement edge found during independent review of shared-control source `7825da6971152576656eee6f19898c1abe8c1d1cb2fe16ff5702abcd27a7cb8a`. The old candidate and all its proof/build artifacts remain unchanged in `shared-control-recovery` and the separately owned native worktree.

One macro, `S1C_SHARED_CONTROLS`, governs the shared declaration and both call sites. It requires OUTLINE_KR plus STEADY_VOICE and, on PI32, SETUP_SRAM, INLINE_DISPATCH, and an undefined `DNBOX_S1_GENERIC_XIP`. Defining GENERIC_XIP to zero still excludes sharing, matching the actual `S1_GENERIC_CODE` section condition. Excluded configurations retain the original inline prepared/generic control arithmetic and prepared wrapper postlude. Host selection under the original outline/steady flags is unchanged.

- `candidate.patch`: incremental old shared candidate → guarded revision.
- `fmac-candidate.patch`: retained FMAC e215 → guarded revision, including the shared-body experiment.
- `candidate/s1c.c`: complete guarded source.
- `old/s1c.c`: unchanged 7825da69 source.
- `original/s1c.c`: retained FMAC source 6e10c78c.
- `TEST-PLAN.md` and `check-selection.py`: focused matrix and selected-source identity checks, authored before source changes. Run only in root's authorized window.
- `identities.json`: frozen inputs. `selection-verification-01/receipt.json` will record actual results after execution.

The focused matrix compiles extracted declarations and call sites with an empty arithmetic stub. It does not build alternate native images. Complete-source preprocessing compares the old and revised default selected translation units separately; no large PCM corpus rerun is needed if they are identical. The existing host proof remains tied to the old source and is reused only through that demonstrated relationship.

An initial patch application failed to match a function-signature line containing attributes. It applied no changes; the preserved `patch-attempt-01.json` pins the unchanged source after failure. The corrected patch used the unique call line as context.

No native build, probe or full guest is performed by this experiment. Root/BM/DSP retain ownership of native adoption and performance gates. The historical rejected generic-only outline and shared-floor changes are not included.
