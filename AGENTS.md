# DnBOX — start here (every agent, every run)
Start with these current project references. Historical evidence is not operating policy.
1. [FINAL-GOAL.md](FINAL-GOAL.md) and [firmware dependencies](docs/FIRMWARE-DEPENDENCIES.md) — current end state, required compiler/Bluetooth pair and qualification limits. [RULES.md](RULES.md) indexes the live hard limits; its archived v2 body is not current authority.
2. `CHECKLISTS.md` — the pass/fail finish line for each lane. Work until your lane's lines are all PASS.
3. `docs/lanes/<your-lane>.md` — your lane's current state, blockers, next item. Keep it current.
4. `CONSOLIDATED-STATE.md` — what is merged into `integration/dnbox-consolidated`, with SHAs.

## The project
DnBOX is firmware for the SMK-37 keyboard (Elite and Pro builds; this repo, `gobbajogger/DnBOX`) plus a website and browser Remote (`gobbajogger/DnBOX-nightly`). The User (gobbajogger) decides finished lanes, design and rule changes; Dot runs everything else.

For playback and firmware regression work, use the [radio-on Pro and Elite working baseline](docs/engineering-delivery/refill-debug/joint-workload-shadow/PRO-ELITE-WORKING-BASELINE-RADIO-ON.md). Keep Bluetooth active in every new test; do not start a radio-off comparison. Run both models in parallel with separate fixtures and evidence. A board-specific or active-radio timing blocker is a blocked gate, not permission to replace it with a single-model or radio-off result.

## Lanes and agents (6 in parallel)
| Agent | Owns | Branch prefix |
|---|---|---|
| sound | Synth One (slot-2 engine), SuperJ6, Chicago, Miami, presets, A/B benches, memory fit | `lane/sound-*` |
| fwui | every firmware screen in R22, battery, pan, pads/LEDs, hold-GLOBE, firmware slider lane, code-space fit | `lane/fwui-*` |
| integ | consolidated branch (both repos), combined Elite/Pro firmware, zero dropouts, BREAK samples, roadmap, #120 voting, cleanup + rename | `lane/integ-*`, writes `integration/dnbox-consolidated` |
| remote | (nightly repo) FunkyBeats port, Remote slider lane, browser Remote, TouchOSC, landscape | `lane/remote-*` |
| web | (nightly repo) website 19 routes, installer, emulator, import/export, 1:1 HTML firmware UI, nightly page | `lane/web-*` |
| test-and-merge | Local gates, Reviews, merge checks (any agent that did not build the work may also run them) | none (comments on PRs) |

## How to work
- Branch from `integration/dnbox-consolidated`; merge it in, never rebase. Keep one draft PR per lane into it (PR events wake Dot).
- Push often so work isn't lost.
- Blocked item: write blocker + fix in your lane file, try another route, keep working the rest. Never wait.
- Riskiest item first. Every push: re-check memory fit (no PSRAM), merge conflicts with the consolidated branch, tests that can't run.

## Local gate (one command)
```
tools/dnbox-gate.sh <lane>          # firmware repo, at the commit you want to gate
```
For new firmware work, pin PI32v2 LLVM 23.1.6-2 **and** the native WL82 Bluetooth stack together, AC79 packaging SDK V1.2.14, and the original synth inputs (`python3 tools/check_original_inputs.py`); if missing, get them from Git or the Library using `docs/LIBRARY-INDEX.md`. Steps: clean-tree, setup, no-loss, limits, host-tests (`host/build_host.sh` + `tests/run_tests.sh`), build-elite-pro (`MODEL=elite|pro ./build.sh` with the checked combined profile), flashmap, budget (XIP free ≥ 0 B, pool margin ≥ 512 B), ui-defects, retired-engine. Last line: `DNBOX-GATE RESULT PASS|FAIL|VOID sha=<sha>`; log in `build/dnbox-gate/`. Post the log as a PR comment naming the SHA. NOT_RUN = FAIL for the full gate before a `gh-pages` fast-forward or `main`. Do not count a stock vendor/legacy invocation of this script as a pass for the combined profile; if the runner cannot verify that profile, record the combined gate as blocked.
Keep the existing gate scopes: once on the combined branch after the final lane merge, before any `gh-pages` fast-forward that is not site-only, and before firmware or code goes to `main`. A site-only `gh-pages` change (site, installer, catalog or test files only) uses the site-only gate instead: the site's own tests, a byte-for-byte match of every listed firmware package with its GitHub release asset, and an independent review. A lane PR into `integration/dnbox-consolidated` needs only its focused tests (plus Elite/Pro builds for firmware), no-loss and, when it changes screens, the independent Review; a missing `dnbox-gate` status flag does not block it.

## Where everything lives
| What | Where |
|---|---|
| Goal, dependency policy, checklists, lane state | `FINAL-GOAL.md`, `docs/FIRMWARE-DEPENDENCIES.md`, `CHECKLISTS.md`, `docs/lanes/*.md` |
| Design references | `docs/design/UI-SOURCE-OF-TRUTH.md`, `docs/design/OWNER-BASELINE-1836.pdf` + `-NOTES.md`, `docs/design/UI-DEFECT-TESTS-SPEC.md` |
| Firmware source / host simulator / tests | `firmware/`, `host/`, `tests/` (`tests/ui_defects/` for UI geometry) |
| Build | `build.sh` → `tools/build.py` |
| Library-only files (SuperJ6 .ipa and AU installer only) | ChatGPT Library; index with SHA256 and restore steps: `docs/LIBRARY-INDEX.md` |
| History (old rules, handoffs, evidence) | Git history and `archive/*` tags. Not instructions. |

## Never
Force-push; push or merge firmware or code to `main` (documentation-only PRs: RULES 9); Secrets in Git; PSRAM; device writes (flash, release, BTIF, USRTRIM, efuse, key_mac, bootloader); GitHub Actions or workflow files; Cursor cloud agents; SuperJ6 .ipa or AU installer in Git; `.img`, `.component` or `.vst3` files in Git (RULES 13).
