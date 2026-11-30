# Tape reporting-only follow-up

Commit `e6afd990e7a86ed4bffa71d3c533457d7cc364af` (tree `c792954661ad9610787b6cb55b825f216499bcd8`), based on frozen public native source `a161895db982d2bc58e0f559e95b0bcbba2c8974` (tree `6802338aafc41a6d5cb7c8997710047bb949f58c`). Worktree is clean.

Only `tests/host/ui_synthone_tape_test.sh` changes: 8 insertions, 3 deletions. No firmware or engine source changes. The `firmware` and `experiments` subtree identities match the native-qualified base exactly. The committed script SHA-256 matches the script used by the focused test run.

## Verification

- Red: existing frozen-source receipt reports 1,488 frames while its actual frame stream contains 1,536. `reproduce_stale_report.py` fails on that mismatch; `red.log` records the assertion.
- Green: `run.sh` runs only `ui-synthone-tape`, with global `X0X_S1C=0`, `X0X_TEST_JOBS=2`. Result: 1/1 selected suite passed, zero failures. Elapsed 25 seconds.
- JSON and final banner derive counts from the successful runtime summary and actual frame coordinates: **1,536 frames, 128 panels, 32 banks, 2 parts, 2 themes, 396 edits, 3,763 checks per mode, 0 tape rejects**.
- Cached and forced frame streams remain identical. Their SHA-256 remains `1501681fafb9e813a1c65d1faf4c6b336bc7e75f97bde41cd09c2083c55d4e6b`, identical to the frozen-source run. The stale-command control produces 1,536 mismatches and is rejected.
- Independent read-only review approved the change; see `review.txt`.

## Receipt distinction

The original full focused run remains **18/18 passed at commit 218e43176fef8a54faa603024883f142847da37b / tree 6802338aafc41a6d5cb7c8997710047bb949f58c**, identical to the public native-qualified base tree. Its receipt is `/home/agent/dnbox-s1-wheel-arp-20261130/evidence/integrated-host-218e4317`.

That receipt was left unchanged: its manifest hash and all 115 listed files were verified intact. This directory is a separate receipt for the later reporting-only change. The full 18-suite selection was not rerun after the reporting edit; only the affected tape suite was rerun. No native build was needed for this test-script-only change.
