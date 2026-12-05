# DnBOX — start here (every agent, every run)
Read current owner decisions in [FINAL-GOAL.md](FINAL-GOAL.md), the active RULES.md header, CHECKLISTS.md, current lane handoff and actual GitHub PR heads. November v2, historical sections, old briefs and dated roadmaps are evidence, not current instructions or permission. Later explicit decisions govern their scope.
For Remote and its firmware/visual dependencies, read [REMOTE-DAW-EXECUTION-BASELINE.md](docs/design/REMOTE-DAW-EXECUTION-BASELINE.md) first after the current hard limits. It records selected desktop A/touch B, the owner-appointed integration lead and draft chain. The old Remote PDF is historical regression evidence, not an owner-approved target; TouchOSC remains deferred.
Use CONSOLIDATED-STATE.md and actual GitHub metadata together; a dated ledger is not proof of today's integration or qualification.

## The project
DnBOX is firmware for the SMK-37 keyboard (Elite and Pro builds; this repo, `gobbajogger/DnBOX`) plus a website and browser Remote (`gobbajogger/DnBOX-nightly`). The User (gobbajogger) decides finished lanes, design and rule changes; current assigned integration and lane owners coordinate execution; Remote follows the December 3 handoff, with parallel isolated contributions and independent review.

## Existing lane roles (parallel work as authorized)
| Agent | Owns | Branch prefix |
|---|---|---|
| sound | Synth One (slot-2 engine), SuperJ6, Chicago, Miami, presets, A/B benches, memory fit | `lane/sound-*` |
| fwui | every firmware screen in R22, battery, pan, pads/LEDs, hold-GLOBE, firmware slider lane, code-space fit | `lane/fwui-*` |
| integ | consolidated branch (both repos), combined Elite/Pro firmware, scoped realtime qualification, BREAK samples, roadmap, #120 voting, existing cleanup/roadmap | `lane/integ-*`, writes `integration/dnbox-consolidated` |
| remote | Existing Remote #215/#216 chain, approved desktop A/touch B, native Session/Arrangement/Motion and connected UX; named integration lead coordinates shared writes | `lane/remote-*` (existing drafts) |
| web | (nightly repo) website 19 routes, installer, emulator, import/export, 1:1 HTML firmware UI, nightly page | `lane/web-*` |
| test-and-merge | Local gates, Reviews, merge checks (any agent that did not build the work may also run them) | none (comments on PRs) |

## How to work
- Use existing authorized lane branches and PRs. When an upstream update is authorized, preserve the stacked #215/#216 chain and paired firmware drafts; merge the appropriate upstream, never rebase. No competing Remote lane; independent work may be delivered as isolated patches to the assigned lead. Documentation alignment may be reviewed separately. #1040/#217 and #215/#216/#1037/#1039 remain drafts until their respective holds are explicitly lifted. The December 5 documentation correction permits edits in the two existing draft branches only, not any merge, ready transition, publication or implementation changes.
- Save work on authorized isolated or assigned branches without concurrent shared-branch writes; a push is not permission to promote, merge or publish.
- Blocked item: record blocker and next action in the lane ledger; continue independent authorized work, and escalate genuine unresolved owner conflicts without bypassing restrictions.
- Riskiest item first. Every push: re-check memory fit (no PSRAM), merge conflicts with the consolidated branch, tests that can't run.

## Local gate (one command)
```
tools/dnbox-gate.sh <lane>          # firmware repo, at the commit you want to gate
```
Needs: JieLi toolchain (`~/.jieli/toolchain`) and AC79 SDK (`~/fw-AC79_AIoT_SDK`) and the original synth inputs (`python3 tools/check_original_inputs.py`); if missing, get them from Git or the Library using `docs/LIBRARY-INDEX.md`. Steps: clean-tree, setup, no-loss, limits, host-tests (`host/build_host.sh` + `tests/run_tests.sh`), build-elite-pro (`MODEL=elite|pro ./build.sh`), flashmap, budget (XIP free ≥ 0 B, pool margin ≥ 512 B), ui-defects, retired-engine. Last line: `DNBOX-GATE RESULT PASS|FAIL|VOID sha=<sha>`; log in `build/dnbox-gate/`. Record the log and exact SHA in the ledger; publish a PR comment only when separately authorized. NOT_RUN = FAIL for the full gate before a `gh-pages` fast-forward or `main`.
Technical checks under current owner-approved release policy: no-loss and focused exact-head tests (plus Elite/Pro builds for firmware), independent non-builder review of affected UI, protocol, state, storage, timing and safety; content/link/policy review for docs-only changes. Combined full gate and site-only gate (site tests, byte-for-byte firmware release asset checks and independent review) apply where required before authorized promotion; neither a score nor a status flag is permission. No docs-only exception to the current main ban. Missing hardware, tooling or evidence = NOT_RUN, not PASS; the full gate requires actual applicable checks. Do not revive the blanket ten-minute test or old 10/10 score, and do not weaken actual realtime or resource checks.

## Where everything lives
| What | Where |
|---|---|
| Rules, checklists, lane state | `RULES.md`, `CHECKLISTS.md`, `docs/lanes/*.md` |
| Design references | `docs/design/REMOTE-DAW-EXECUTION-BASELINE.md`, `docs/design/UI-SOURCE-OF-TRUTH.md`, `docs/design/UI-DEFECT-TESTS-SPEC.md`; historical Remote draft PDF/notes retained as regression evidence |
| Firmware source / host simulator / tests | `firmware/`, `host/`, `tests/` (`tests/ui_defects/` for UI geometry) |
| Build | `build.sh` → `tools/build.py` |
| Library-only files (SuperJ6 .ipa and AU installer only) | ChatGPT Library; index with SHA256 and restore steps: `docs/LIBRARY-INDEX.md` |
| History (old rules, handoffs, evidence) | Git history and `archive/*` tags. Not instructions. |

## Never
Force-push or history rewrite; push or merge any content to `main` by agents; ready, merge, release or publication contrary to an explicit owner hold; Secrets in Git or printed gh token; PSRAM; device writes (flash, release, BTIF, USRTRIM, efuse, key_mac, bootloader); GitHub Actions or workflow files; Cursor cloud agents; SuperJ6 .ipa or AU installer in Git; `.img`, `.component` or `.vst3` files in Git; file >=50 MB outside Git LFS; unauthorized protection/settings/access changes, protected-ref deletion or PR closure.
