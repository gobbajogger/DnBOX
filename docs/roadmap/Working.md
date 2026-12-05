# Working

Generated from `CONSOLIDATED-STATE.md` by `tools/generate_roadmap.py`. Do not edit.

| Item | Move | Status | Owner | Merge | Dependencies | Next action |
|---|---|---|---|---|---|---|
| M0: Start files and green gates | M0 | working | integ |  |  | Complete exact-head checks and integrate; no move completion asserted |
| M1: Sound engines | M1 | working | sound |  | M0 | Complete exact-head checks and integrate; no move completion asserted |
| M2: Firmware UI | M2 | working | fwui |  | M0 | Coordinate M1 control lists and shared memory budget; qualify combined engines and UI before completion |
| M3: Remote | M3 | working | remote |  | M0 | Continue #215/#216 with paired #1037/#1039 under docs/design/REMOTE-DAW-EXECUTION-BASELINE.md; review isolated contributions through cd362b01; approved desktop A/touch B, source-backed parity, connected Session/Arrangement/Motion and device/responsive qualification. TouchOSC deferred; remain working and Draft. |
| M4: Website | M4 | working | web |  | M0 | Use M2 render inputs as they arrive; require final same-SHA render parity before completion |
| M5: BREAK samples, LSan and roadmap | M5 | working | integ |  | M0 | Complete exact-head checks and integrate; no move completion asserted |
