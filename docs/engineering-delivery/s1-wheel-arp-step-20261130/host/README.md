# Final integrated focused host regression

**PASS: 18/18 requested suites; zero failures, zero selected not-run results, no missing or extra test results; exit code 0.**

Source commit: `218e43176fef8a54faa603024883f142847da37b`.
Source tree: `6802338aafc41a6d5cb7c8997710047bb949f58c`.
Both identities remained unchanged and tracked files remained clean before and after the run.

Started 2026-11-30T15:03:16+00:00, finished 2026-11-30T15:07:41+00:00; elapsed 265 seconds.
Isolated checkout: `/home/agent/dnbox-s1-wheel-arp-20261130/integrated-host-218e4317`.

## Invocation and evidence

`run.sh` records the exact command and four explicit environment values: global `X0X_S1C=0`, `X0X_TEST_JOBS=2`, `S1_MOD_STOCK_BANKS`, and `S1_MOD_STOCK_PACK`. Suites retain their own explicit internal overrides. The authenticated stock pack SHA-256 is recorded in `source-before.json`.

`suite.log` is the runner output; `logs/` contains the full per-suite and nested logs; `runner-results/` preserves the raw result and time files; `results.json` and `results.tsv` list exactly the 18 requested suites. `SHA256SUMS` covers the saved evidence. No source edits, native builds, or optional suite expansion were performed.

## Observed coverage

| Suite | Result | Logged coverage |
|---|---|---|
| `synthone-sequence-arp` | PASS | 20 owner/scenario cases |
| `synthone-mod-factory` | PASS | 694 legacy + 694 foreign + 906 stock programs, 0 failures; 99,936 + 130,464 immutable source writes |
| `synthone-mod-law` | PASS | 3,840 writes, all CC1 positions, five tempi, synchronized/unsynchronized |
| `synthone-mod-wheel` | PASS | 1,309 checks per owner; both owners |
| `ui-arp-keybed` | PASS | 17,373 checks |
| `ui-arp-seq` | PASS | 107 checks; base and hooks-off variants; six mutants rejected |
| `ui-arp-engine-compact` | PASS | 237 checks |
| `ui-synthone-direct` | PASS | 5,687 checks; 92 sound controls on both parts |
| `ui-synthone-tape` | PASS | 1,536 frames per mode; 128 panels; 396 live edits; 3,763 checks per mode; warm equals forced; all 1,536 stale-control mismatches detected; zero tape rejects |
| `ui-performance-controls` | PASS | 895 checks |
| `ui-seq-piano-roll` | PASS | 1,303 and 1,470 checks; cached equals forced; four runtime mutants rejected |
| `perf-wheel-motion` | PASS | 76 checks |
| `rec-37-physical-keys` | PASS | 1,250 checks |
| `freeplay-live-keys` | PASS | 18,001 checks |
| `chicago-modulation-controls` | PASS | 98,322 checks; all 16,384 control pairs |
| `chicago-drive-controls` | PASS | 528 checks; all 128 pinned values; full state equality |
| `ui-pattern-field-dispatch` | PASS | 49,537 checks |
| `chicago-modulation-hoist` | PASS | 13,972,422 channel samples and 49,152 calls at each of -O2 and -Os; PCM/state/histories bit-exact |

## Reporting details

The runner emits an unconditional SMK package skip note although that package test was not selected. This is not a skipped requested suite: all 18 selected names have an explicit `ok` result.

The tape test asserts and produces 1,536 frames, and its runtime log reports 128 panels, 396 live edits and 3,763 checks. Its final banner and static JSON fields still say 1,488 frames / 124 panels / 392 edits. The table above uses the actual runtime counts; source was left frozen. Cached and forced frame text is identical with SHA-256 `1501681fafb9e813a1c65d1faf4c6b336bc7e75f97bde41cd09c2083c55d4e6b`.
