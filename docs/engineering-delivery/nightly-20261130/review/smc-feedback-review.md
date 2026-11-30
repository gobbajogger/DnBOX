# Isolated SMC feedback cache review

Base: `8de950cef9358805f79a0e0811f947d8e2b99512`. Reviewed commit: `a7efecf60ccd2feea708ee90a012066d16a9beff`.

**Recommendation:** include this isolated commit after fresh Elite/Pro build, map, package and native qualification on the resulting tree. Root accepted the recommendation and owns final native qualification. This review does not qualify a whole historical lab branch.

## Source finding

The 13-line production diff replaces private `lit[128]` plus `known[128]` arrays with `feedback[43]` (`0` unknown, `1` sent off, `2` sent on). The publisher already visited exactly 43 distinct destinations: notes 0–31, 46–47, and 91–99. Every desired state is boolean. Both reset sites clear the new cache, whole project reset clears the containing structure, and only a successful send under the unchanged connection epoch acknowledges a value. No serialized structure or external ABI uses this cache. The direct Synth One family state is a separate member and is preserved.

All four production hunks and all eight test-file updates apply cleanly to the merged base. Raw arrays save 213 bytes per peer. Same-topology host symbol sizes are 800 bytes before and 588 bytes after: **212 bytes saved per configured peer after alignment**. The production default has one peer; the opt-in two-peer topology would save 424 bytes. This is a native estimate until the final target map confirms it.

## Fresh focused results

| Test | Configuration | Result |
| --- | --- | --- |
| Feedback extraction | Actual production LED/frame functions | PASS: 1,920 expectations |
| Link extraction | One and two peers | PASS: 22 cases |
| Full-app reachability | Common configuration below | PASS: all four routes |
| Full-app drum mapping | Common configuration below | PASS: 22 active + 10 inactive LED positions, 30 continuous writes |
| Full-app multi-peer | Fixture explicitly enables `BLEC_TWO_PEER=1` | PASS: 5,781 checks |
| Full-app Pause/backpressure | Common configuration below | PASS: 414 checks |
| Full-app port/epochs | Explicit `BLEC_TWO_PEER=1` | PASS: 2,677 checks |

Common environment: `X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_LOAD=0`, with compiler definitions `-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1`. The default peer topology remains one. Runs use only the temporary independent source copy.

## Explicit failures and limits

- The older port fixture unconditionally addresses two peers but omits `BLEC_TWO_PEER=1`. It fails at line 64 on both untouched base and the cache change under the default one-peer topology. Its intended explicit two-peer configuration passes all 2,677 checks.
- `project_runtime_test.sh` stops in the generic fixture at line 102, expecting `ui_project_reset() == 0` while a physical note is held. It stops before the SMC-specific fixture and does not exercise the changed cache. This is not counted as a pass.
- The SMC project fixture was then compiled separately with the common definitions plus `X0X_SMK_CAPTIONS=1`, `X0X_BASS_PRESET_PREVIEW=1`, and `X0X_BASS_TAGGED_SOUND=1`. It stops at line 90's reset/confirmation expectation **identically on untouched 8de and the cache candidate**, before the feedback assertions. This is not counted as a pass. Project reset, loss and cache invalidation still receive focused passing coverage in the extraction/link, multi-peer and port suites.

No full-suite, native-fit or hardware PASS is claimed here. Exact source hashes and machine-readable results are in `source-manifest.json` and `smc-feedback-review.json`; full logs are in `smc-checks/`.
