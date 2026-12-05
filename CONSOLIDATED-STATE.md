# Consolidated source ledger

## 2026-12-04 Remote direction and 2026-12-05 source checkpoint

Remote remains WORKING. [Current execution baseline](docs/design/REMOTE-DAW-EXECUTION-BASELINE.md). The selected desktop A/touch B replaces the disowned historical layout target; TouchOSC remains deferred per [FINAL-GOAL.md](https://github.com/gobbajogger/DnBOX/blob/131d8d8ce66f68201360efe214df4abf940eedaa/FINAL-GOAL.md). #215/#216 and paired firmware #1037/#1039 remain open drafts, not qualified/merged work. December 4 observed firmware integration f087d5edc1d17a691cd62f1ea93151be464f3011; December 5 observed firmware integration 131d8d8ce66f68201360efe214df4abf940eedaa, seven commits later, and website integration 10f0e835d15cb2c2142d816824e707012f83df52, unchanged. Review [isolated contribution through cd362b01](https://github.com/gobbajogger/DnBOX-nightly/pull/216#issuecomment-7429152131) without treating it as the active #216 head. [Reported paired qualification](https://github.com/gobbajogger/DnBOX-nightly/pull/216#issuecomment-7411652378) requires retrieval of exact firmware source and remaining physical/independent checks. Firmware documentation PR #1040 still lacks current integration ancestry; no merge/rebase for this correction. Verify heads again before action. Prior state block, dated receipts and merged items below retain historical evidence. No product completion or deployment is claimed.

Requested clean-start references (merged start files, not full-gate qualification):
- **START-FW:** `gobbajogger/DnBOX@ea4d1d37edca8dd39469573107a49309d0ea68d7` (firmware PR #955).
- **START-NT:** `gobbajogger/DnBOX-nightly@bc3ed20d69159a01e82e079fa7e1cbbf66cab2ce` (nightly PR #136).

Inherited consolidated baseline: `e742be7bd0d01323c899de6e156f40b85ee451db`.
This tree contains the supplied RULES.md v2 start-file/removal payload for PR #955. The eventual normal merge SHA is recorded by GitHub on that PR; no complete lane, full Local gate, product release or Pages publication is asserted here.

Broad unmerged work is retained at `backup/integ-before-start-split-20261116`, exact tip `246ea3718c6c72ba80bbd1aafcd5356f871c78c8`. Gate/environment corrections move to an independent follow-up; other product work remains in the backup and its original lane branches. No unique history is deleted.

## Firmware UI integration

On 21 November 2026, Integ merged [PR #975](https://github.com/gobbajogger/DnBOX/pull/975) from `lane/fwui` into `integration/dnbox-consolidated`. The merge `3e307cfa455d22dfca5e4ef439080816b4e4f859` contains the tested head `9dd6f2df020340f7a82ab241ef07c6ec16195ebc` and the prior consolidated tip `1c82772bac9a33f030bf954ec6151987aef2cbb8`. The 37 focused registrations, both stock builds and the independent 10/10 screen review passed. The firmware lane tracks the combined hold-GLOBE and pad/LED checks. [Merge](https://github.com/gobbajogger/DnBOX/commit/3e307cfa455d22dfca5e4ef439080816b4e4f859) · [FWUI checklist](docs/lanes/fwui.md)

## Machine-readable roadmap state

```json
{
  "items": [
    {
      "id": "M0",
      "title": "Start files and green gates",
      "move": "M0",
      "status": "working",
      "merge_sha": "",
      "owner": "integ",
      "dependencies": [],
      "next_action": "Complete exact-head checks and integrate; no move completion asserted"
    },
    {
      "id": "M1",
      "title": "Sound engines",
      "move": "M1",
      "status": "working",
      "merge_sha": "",
      "owner": "sound",
      "dependencies": [
        "M0"
      ],
      "next_action": "Complete exact-head checks and integrate; no move completion asserted"
    },
    {
      "id": "M2",
      "title": "Firmware UI",
      "move": "M2",
      "status": "working",
      "merge_sha": "",
      "owner": "fwui",
      "dependencies": [
        "M0"
      ],
      "next_action": "Coordinate M1 control lists and shared memory budget; qualify combined engines and UI before completion"
    },
    {
      "id": "M3",
      "title": "Remote",
      "move": "M3",
      "status": "working",
      "merge_sha": "",
      "owner": "remote",
      "dependencies": [
        "M0"
      ],
      "next_action": "Continue #215/#216 with paired #1037/#1039 under docs/design/REMOTE-DAW-EXECUTION-BASELINE.md; review isolated contributions through cd362b01; approved desktop A/touch B, source-backed parity, connected Session/Arrangement/Motion and device/responsive qualification. TouchOSC deferred; remain working and Draft."
    },
    {
      "id": "M4",
      "title": "Website",
      "move": "M4",
      "status": "working",
      "merge_sha": "",
      "owner": "web",
      "dependencies": [
        "M0"
      ],
      "next_action": "Use M2 render inputs as they arrive; require final same-SHA render parity before completion"
    },
    {
      "id": "M5",
      "title": "BREAK samples, LSan and roadmap",
      "move": "M5",
      "status": "working",
      "merge_sha": "",
      "owner": "integ",
      "dependencies": [
        "M0"
      ],
      "next_action": "Complete exact-head checks and integrate; no move completion asserted"
    },
    {
      "id": "M6",
      "title": "Combined qualification and delivery",
      "move": "M6",
      "status": "pending",
      "merge_sha": "",
      "owner": "integ",
      "dependencies": [
        "M1",
        "M2",
        "M3",
        "M4",
        "M5"
      ],
      "next_action": "Complete exact-head checks and integrate; no move completion asserted"
    }
  ]
}
```


## Nightly TEST consolidation — 30 November 2026

[PR #1023](https://github.com/gobbajogger/DnBOX/pull/1023) records the combined Synth One idle/direct controls and playback screen changes, plus isolated SMC memory commit `a7efecf6`. The installable 0.0.31 Elite/Pro binaries are built from public source `8c92eaa1ea45924d7f121b9de7d7db2be8247b0f` (tree `45e6321b7e99c43173737cabb97be6b2b861be08`). See [the branch audit, exact package identities, independent reviews and scoped native/host evidence](docs/engineering-delivery/nightly-20261130/README.md). This entry does not mark historical whole-product checklist items complete. GitHub records the resulting merge commits; firmware `main` remains outside the TEST publication.
