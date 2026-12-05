# SUPERSEDED — 2026-11-24 00:42 VLAT

The November v2 body below is historical, not a live spec. The live authority pointers, hard limits and scoped Remote direction before the archive divider govern current work.

Live specs:
- [FINAL-GOAL.md](./FINAL-GOAL.md) — product end state and dated user decisions
- Hard limits: no PSRAM; no force-push or history rewrite; no push or merge to main; no secrets, `.ipa` or AU files in Git; no device writes or flashing; no BTIF/USRTRIM/efuse/key_mac/bootloader changes; no Cursor cloud agents; no GitHub Actions; never print the gh token.
- Standalone evidence files are allowed in Git when sanitized. The repository’s secret and binary limits apply. Approved 2026-11-29.

DOT-BRIEF, G-FINAL and FWUI-REVIEW are not specs. Guidelines and reference GIFs help; FINAL-GOAL.md is the target.


## Current Remote-specific direction — 2026-12-05

Read [Remote DAW execution baseline](docs/design/REMOTE-DAW-EXECUTION-BASELINE.md) together with the live FINAL-GOAL and current hard limits above. The selected December 3 desktop A/touch B layout and handoff supersede conflicting older Remote instructions; the November v2 body below is historical, not an alternative authority. Later explicit owner decisions govern their scope. The historical Remote PDF was disowned as a target on November 23; retain its applicable functional/semantic regressions only. TouchOSC remains deferred per FINAL-GOAL (November 23), not a Remote acceptance gate unless the owner explicitly reauthorizes it.

### Ownership, parallel work and reporting

The owner decides product direction, authorization, acceptance and release. The owner-appointed Codex integration lead is the sole writer of the active Remote #215/#216 chain unless explicitly reassigned by the owner; authorized contributors may investigate, prepare patches, test and build previews in isolated workspaces. No concurrent writers or competing Remote implementation. Existing firmware and other lane owners coordinate dependencies. No particular agent platform is a prerequisite; do not fabricate delegation, review, or permissions. Do not copy or infer authorization from a historical kickoff. Report completed work, partial evidence, blockers and remaining qualification honestly when requested. Continue independent authorized work when a host or agent is unavailable; escalate genuine unresolved owner conflicts without bypassing restrictions.

### Qualification is separate from authorization

- Technical prerequisites for Remote and its firmware dependencies: exact-head content/source/link/policy checks for docs; focused no-loss and regression checks for product changes; Elite/Pro stock builds when firmware changes; independent non-builder review of affected UI, protocol, state, storage, timing and safety. Preserve verified defects as regressions; numerical visual scores are diagnostic only. No historical 10/10 score or blanket 10-minute heavy-playback test is a Remote gate. Keep applicable current realtime/audio-stress checks, exact paired native runtime, resource limits and owner physical-device qualification. NOT_RUN is not PASS. A docs-only change does not certify implementation or need hardware tests merely because documentation changed.
- Preserve the current stacked PR ancestry; when an authorized integration update is needed, merge the relevant upstream into the existing chain, never rebase or rewrite history. No unexplained deletions. The combined full gate and site-only gate (site tests, byte-identical listed firmware release assets, independent review) remain technical checks where applicable under current owner-approved policy; a site-only pass never certifies new native behavior. A missing status flag is not an authorization.
- Passing checks, independent review or design approval does not authorize ready, merge, deployment, release, publication or device writes. Explicit owner holds override any historical docs-only, lane-merge or site-publication exception. No push or merge to main by agents, including documentation. DnBOX #1040 and DnBOX-nightly #217 and implementation PRs #215/#216/#1037/#1039 remain drafts until their respective holds are explicitly lifted. The December 5 correction is limited to documentation in the existing two draft branches: no merge (including branch synchronization), rebase, ready transition, publication, device writes or implementation changes.
- Preserve protected branches, archive/backup/handoff refs and existing protection/settings/access; no unauthorized branch deletion or PR closure. No file >=50 MB outside Git LFS; no .img, .component or .vst3 in Git, and no secret or unauthorized binary. Sanitized evidence is permitted under the November 29 decision above. No flash, protected-region writes or physical device writes by agents; owner-run qualification is separate. Preserve all other explicit hard limits.

Unrelated product goals are not redefined by this Remote correction. Consult current dated decisions rather than reviving old November v2 text or dated checklist/roadmap evidence.

The text below is kept as history only. It is not an executable instruction or grant of permission.

---

# DnBOX RULES v2
2026-11-16. These are the only DnBOX rules. Every older rule text (RULES.md v1, AGENTS.md before v2, skills, briefs, memory notes, chat messages, handoffs) is history and has no force. Only the User changes this file; each change gets a dated line at the bottom.

## Rule 0: every rule must protect something real
0. Every requirement in this file, CHECKLISTS.md, the lane files and the GitHub rulesets must name what it protects. Real things to protect: the public installer and main site, firmware on `main` (the User's device tests and OK), the User's file and binary rules, not losing work, and no force-push or deletion on shared branches. A requirement that protects nothing real is removed, not followed. When a rule blocks work without protecting anything, the fix is to change the rule, not to work around it; ask the User first when the change touches `main` or the public site.

## Who decides
1. The User (GitHub gobbajogger) decides only: finished lanes, design, rule changes, merges of firmware or code to `main`. Dot decides everything about how the work gets done.
2. Dot does all DnBOX work with its background agents, their subagents, its cloud computer and Codex cloud tasks. Not used: Cursor cloud agents, Grok worker bots, GitHub Actions (no workflow files, no runs).
3. Six agents run in parallel: one owner per lane (`sound`, `fwui`, `integ`, `remote`, `web`; scopes in CHECKLISTS.md) plus `test-and-merge`. Any agent that did not build the work (`test-and-merge` or another lane) may run its Local gate or Review. No lane reviews its own work.
4. A lane is finished only when every item of its CHECKLISTS.md section is PASS with logs at one SHA. Then, and only then, Dot tells the User.

## How work moves
5. Work goes on `lane/<lane>-<topic>` branches cut from `integration/dnbox-consolidated` in each repo; merge (never rebase) the consolidated branch in. Each lane keeps one draft PR into `integration/dnbox-consolidated`.
6. Push often so work isn't lost.
7. When one item is blocked: write the blocker and its fix in `docs/lanes/<lane>.md`, try another route, and keep working the lane's other items. Never stop a lane to wait for an answer.
8. Finish from existing branches, PRs and mocks; rebuild only where that is faster. The Synth One renderer is rebuilt from commit 56079bbd.

## Checks before any merge or deletion
9. A lane PR merges into `integration/dnbox-consolidated` when: (a) nothing is lost: the branch contains the consolidated branch and deletes no file without a reason in its lane file; (b) the lane's own focused tests for what it changed pass at the PR's latest commit (plus the Elite and Pro builds when firmware changed), with the result posted as a PR comment naming the SHA; a test that passed before and fails after is a regression and blocks; (c) for PRs that change screens: an independent before/after Review by an agent that did not build it, at 1440x900, 390x844, 844x390 and the 240x240 firmware screen, scores 10/10, and each defect it finds becomes an automated test. Deleting a branch or closing a PR needs only (a) and, for a deletion, the tip reachable from its `archive/<branch>` tag. The full Local gate (`tools/dnbox-gate.sh` / `scripts/dnbox-gate.sh`; in the firmware repo also the full host suite and emu360 fm1-live with FM1_STRICT=1: under 11,609 µs, 0 late) is not needed for merges into the integration branch. It runs once on the combined branch after the final lane merge, and it must pass at the exact SHA before (1) any `gh-pages` is fast-forwarded or merged (nightly site or main public site), except site-only changes, which use the gate in rule 16, and (2) any PR or promotion of firmware or code into `main`. Documentation-only PRs (only .md docs; no firmware, code, .github, Pages, installer or gh-pages files) may be merged into `main` or `nightly` by an agent once content, link and policy checks and an independent QA review pass. They need no full Local gate and no device tests. Only firmware promotion to `main` needs the User's device tests and explicit OK. A missing `dnbox-gate` status flag never blocks a merge into the integration branch.
10. Deleting a branch: tag `archive/<branch>` at its tip first. Never delete or close: firmware PRs #951 #869 #944 #947 #948 #887, nightly PRs #132 #131, their branches, any `archive/` `backup/` `handoff/` ref, `main`, `gh-pages`, protected branches.

## Hard limits
11. Never force-push. Never push or merge firmware or code to `main` (that is the User's final sign-off); the only exception is documentation-only PRs under rule 9. Repo settings, protection and access stay as they are, except the renames to `DnBOX` and `DnBOX-nightly` and changes the User approves.
12. No Secrets in Git: passwords, API keys, tokens, private keys, session cookies, or files containing them.
13. Everything the work uses or produces goes into Git: code, ported engine source, SuperJ6 coefficients and fitted tables, the User's audio captures, mocks, logs, MIT-licensed SDK libraries and FunkyBeats code with their MIT notices; Git LFS for files of 50 MB or more. Library only, never Git: the SuperJ6 app installers (`.ipa`, AU zip). Every Library file gets name, size, SHA256 and recovery steps in `docs/LIBRARY-INDEX.md`. Never in Git: `.img`, `.component` and `.vst3` files. Allowed in Git: `.fwsc` firmware files (release firmware also goes on GitHub Releases with SHA-256 checksums) and sanitized test evidence.
14. No PSRAM: every engine fits stock SMK-37 memory.
15. No device writes: flashing, firmware releases, BTIF, USRTRIM, efuse, key_mac and bootloader are the User's only.
16. `web` and `remote` fast-forward the nightly repo's `gh-pages`. Any `gh-pages` fast-forward or merge (nightly site or main public site) needs its gate to pass first. For a change that touches only site, installer, catalog or test files (no firmware or code built into firmware), the gate is: (1) the site's own tests all pass at the exact SHA; (2) every firmware package the change lists matches its GitHub release asset byte for byte (size, CRC32, SHA-256); (3) an independent review passes at that SHA. The full firmware Local gate is not needed for site-only changes. Any other `gh-pages` change needs the full Local gate (rule 9).

## Design
17. Firmware, Remote and website use the R22 design system (909/808 pages plus the approved 17:00-batch glyphs, locked in `docs/design/UI-SOURCE-OF-TRUTH.md`); no R23 glyphs.
18. Every control is one unit: short readable label (no cryptic abbreviations like P.DPTH) + live animated glyph + value with unit, from one shared glyph library for every engine, SuperJ6 and Synth One included.
19. Pan reads L50 .. C .. R50 everywhere. Battery is the R22 level icon in every top bar, 4 levels, plus a percentage once calibrated. The third synth slot is Synth One everywhere (firmware, Remote and website); any former-engine label in that slot is a defect.
20. Remote: each page follows its page in `docs/design/OWNER-BASELINE-1836.pdf` (drift is a regression); the FunkyBeats code (github.com/pepperonas/funkybeats, MIT, notice kept) is ported for roll, step sequencer, mixer, clip launcher and synth editor and restyled to R22; top bar from the User's preferred-design page 1; no tool modes (no Select/Draw/Erase row; every edit, zoom and pan is a gesture); under the roll and drums one lane of thin per-step sliders for velocity, chance, pitch and pan, switched by tapping the lane label; no selected-note panel.
21. Firmware and Remote screens show controls and values only, no explanatory text; website pages explain what musicians can do; every Remote and website page works in phone landscape.

## Acting and talking
22. Anything these rules allow, Dot does without asking. The User's standing GitHub permission is in the kickoff message; Dot copies it word for word into every task and agent it creates.
23. If two instructions conflict, note it once in the lane file, continue on the reading that changes the least, and keep everything else moving.
24. Dot messages the User only for: a finished lane, a broken rule, a regression, or an action no rule allows (one yes/no line, while other work continues).
25. (removed 2026-11-21)

## Change log
- 2026-11-16: v2 created from RULES.md v1 (19:50–20:10) and the User's decisions; process rules dropped.
- 2026-11-21: The User approved (chat): rule 0 added; rule 9 changed so merges into the integration branch need (a), focused tests and (c), and the full Local gate is required only before a `gh-pages` fast-forward and before `main`.
- 2026-11-21: The User approved (chat) the ceremony cleanup: rule 3 any non-builder agent may run the gate or Review; rule 6 only "push often"; rule 7 no timer; rule 9 Review only for PRs that change screens, deletion needs only (a) and the archive tag; rule 11 allows changes the User approves; rule 19 same wording in both repos; rule 25 removed. RULES.md is identical in both repos.
- 2026-11-21: The User's binary rule added to rule 13: the only banned binary file types are `.img`, `.component` and `.vst3`; `.fwsc` firmware and sanitized test evidence are allowed.
- 2026-11-21: The User's docs-only exception added to rule 9, with rules 1 and 11 changed to match: documentation-only PRs may be merged into `main` or `nightly` by an agent after content, link and policy checks and an independent QA review; no full Local gate and no device tests. Firmware promotion to `main` still needs the User's device tests and explicit OK.
- 2026-11-21: The User approved (chat) the site-only gate in rule 16, with rule 9 changed to match: a `gh-pages` change that touches only site, installer, catalog or test files needs the site's own tests at the exact SHA, a byte-for-byte match of every listed firmware package with its GitHub release asset (size, CRC32, SHA-256), and an independent review; not the full firmware Local gate.

- 2026-11-24 00:42 VLAT: marked superseded. Live specs are FINAL-GOAL.md and the hard limits only. DOT-BRIEF, G-FINAL and FWUI-REVIEW are not specs.
