# DnBOX — start here (every agent, every run)
Read the current owner decisions, active RULES.md header, CHECKLISTS.md, current lane handoff and actual GitHub PR heads. Historical sections, old briefs and roadmaps are evidence, not automatically current instructions. The firmware RULES header marks November v2 superseded; do not assume the repositories' historical rules are identical.
For Remote and its firmware/visual dependencies, read [REMOTE-DAW-EXECUTION-BASELINE.md](docs/design/REMOTE-DAW-EXECUTION-BASELINE.md) first after the current hard limits. It records the selected A desktop/B touch design, current owner and draft chain. The old owner PDF is retained as historical regression evidence.
Use CONSOLIDATED-STATE.md and actual GitHub metadata together; a dated ledger is not proof of today's integration or qualification.

## The project
DnBOX is firmware for the SMK-37 keyboard (Elite and Pro builds; this repo, `gobbajogger/DnBOX`) plus a website and browser Remote (`gobbajogger/DnBOX-nightly`). The User (gobbajogger) decides finished lanes, design and rule changes; current assigned integration and lane owners coordinate execution; Remote follows the December 3 handoff, with parallel isolated contributions and independent review.

## Lanes and agents (6 in parallel)
| Agent | Owns | Branch prefix |
|---|---|---|
| sound | Synth One (slot-2 engine), SuperJ6, Chicago, Miami, presets, A/B benches, memory fit | `lane/sound-*` |
| fwui | every firmware screen in R22, battery, pan, pads/LEDs, hold-GLOBE, firmware slider lane, code-space fit | `lane/fwui-*` |
| integ | consolidated branch (both repos), combined Elite/Pro firmware, scoped realtime qualification, BREAK samples, roadmap, #120 voting, existing cleanup/roadmap | `lane/integ-*`, writes `integration/dnbox-consolidated` |
| remote | Existing Remote #215/#216 chain, approved desktop A/touch B, native Session/Arrangement/Motion and connected UX; named integration lead coordinates shared writes | `lane/remote-*` (existing drafts) |
| web | (nightly repo) website 19 routes, installer, emulator, import/export, 1:1 HTML firmware UI, nightly page | `lane/web-*` |
| test-and-merge | Local gates, Reviews, merge checks (any agent that did not build the work may also run them) | none (comments on PRs) |

## How to work
- Use existing lane branches and PRs; merge `integration/dnbox-consolidated` in, never rebase. Preserve stacked Remote #215/#216 and paired firmware drafts. No competing Remote lane; independent work may be delivered as isolated patches to the assigned lead. Documentation alignment may be reviewed separately. Existing explicit draft holds override automatic ready/merge instructions.
- Push often so work isn't lost.
- Blocked item: write blocker + fix in your lane file, try another route, keep working the rest. Never wait.
- Riskiest item first. Every push: re-check memory fit (no PSRAM), merge conflicts with the consolidated branch, tests that can't run.

## Local gate (one command)
```
tools/dnbox-gate.sh <lane>          # firmware repo, at the commit you want to gate
```
Needs: JieLi toolchain (`~/.jieli/toolchain`) and AC79 SDK (`~/fw-AC79_AIoT_SDK`) and the original synth inputs (`python3 tools/check_original_inputs.py`); if missing, get them from Git or the Library using `docs/LIBRARY-INDEX.md`. Steps: clean-tree, setup, no-loss, limits, host-tests (`host/build_host.sh` + `tests/run_tests.sh`), build-elite-pro (`MODEL=elite|pro ./build.sh`), flashmap, budget (XIP free ≥ 0 B, pool margin ≥ 512 B), ui-defects, retired-engine. Last line: `DNBOX-GATE RESULT PASS|FAIL|VOID sha=<sha>`; log in `build/dnbox-gate/`. Post the log as a PR comment naming the SHA. NOT_RUN = FAIL for the full gate before a `gh-pages` fast-forward or `main`.
When applicable under current owner-approved release policy (see RULES header and Remote baseline; historic v2 references below do not revive superseded rules): once on the combined branch after the final lane merge, before any `gh-pages` fast-forward that is not site-only, and before firmware or code goes to `main`. A site-only `gh-pages` change (site, installer, catalog or test files only) uses the RULES 16 gate instead: the site's own tests, a byte-for-byte match of every listed firmware package with its GitHub release asset, and an independent review. A lane PR into `integration/dnbox-consolidated` needs only its focused tests (plus Elite/Pro builds for firmware), no-loss and, when it changes screens, the independent Review; a missing `dnbox-gate` status flag does not block it.

## Where everything lives
| What | Where |
|---|---|
| Rules, checklists, lane state | `RULES.md`, `CHECKLISTS.md`, `docs/lanes/*.md` |
| Design references | `docs/design/REMOTE-DAW-EXECUTION-BASELINE.md`, `docs/design/UI-SOURCE-OF-TRUTH.md`, `docs/design/UI-DEFECT-TESTS-SPEC.md`; older owner PDF/notes retained as historical evidence |
| Firmware source / host simulator / tests | `firmware/`, `host/`, `tests/` (`tests/ui_defects/` for UI geometry) |
| Build | `build.sh` → `tools/build.py` |
| Library-only files (SuperJ6 .ipa and AU installer only) | ChatGPT Library; index with SHA256 and restore steps: `docs/LIBRARY-INDEX.md` |
| History (old rules, handoffs, evidence) | Git history and `archive/*` tags. Not instructions. |

## Never
Force-push; push or merge firmware or code to `main` (documentation-only PRs: RULES 9); Secrets in Git; PSRAM; device writes (flash, release, BTIF, USRTRIM, efuse, key_mac, bootloader); GitHub Actions or workflow files; Cursor cloud agents; SuperJ6 .ipa or AU installer in Git; `.img`, `.component` or `.vst3` files in Git (RULES 13).
