# Synth One wheel and arp controls implementation plan

> **For agentic workers:** Use debugging and test-driven development for each
> bounded implementation. Root integrates and independently verifies the result.

**Goal:** Implement preset-aware/custom wheel mapping, arp sequence playback and
hold-pad/keybed step entry.

**Architecture:** Extend existing Synth One patch metadata and runtime input
ownership. Reuse the direct editor and ARP SEQ step protocol. Separate workers
own wheel, playback and keybed input files; root owns shared integration and UI.

**Tech stack:** C/C++, Python preset tools, host C fixtures, JieLi pi32v2 builds.

**Spec:** `docs/superpowers/specs/2026-11-30-s1-wheel-arp-step-design.md`.

## Global constraints

Preserve stock flash/RAM and the existing 8192 B pool reserve with at least 512 B
margin. No PSRAM, voice reduction, device writes, production promotion, history
rewrites or Actions. The initial `f52b5045` source overflowed XIP by 96/88 B;
the predecessor's `67688064` fit correction was integrated before this work's
final source freeze. Native size remained an implementation dependency.

## Review focus

Held wheel across a preset/part switch must not overwrite the next patch.
Old projects and factory/imported presets must retain a deterministic route.
Short sequencer notes and simultaneous live notes must release their own input.
Pad/keybed aliases must not generate phantom notes or swallow unrelated releases.
Queued compound step edits must all apply or leave a visible retry result.

## Task 1 — wheel routing (modwheel worker)

Own `engine.c`, Synth One metadata/import/storage, and wheel tests. Reproduce the
disabled Synth One branch. Add compact route metadata with a synthetic patch
field; prove factory defaults and project round trips. Expose the route choice
and destination API to root. Test CC1, physical wheel, knob takeover, held-wheel
preset switches and part isolation. Commit the bounded change.

- [x] Observe failing wheel regression.
- [x] Implement route and default import.
- [x] Verify relevant wheel and persistence cases; commit.

## Task 2 — sequence arp playback (arp_playback worker)

Own `original_runtime.c` and runtime tests. Reproduce the shipping compact
profile's sequence-input bypass. Correct Synth One arp note ownership and
release routing. Test ordinary patches, arp patterns, short notes, overlapping
live input, stop/restart and both runtime owners. Commit the bounded change.

- [x] Observe failing real-engine sequence/arp regression.
- [x] Implement the smallest source-aware fix.
- [x] Verify affected runtime cases; commit.

## Task 3 — held-step keybed entry (source_and_tests worker)

Own `ui.c` gesture/input sections and gesture tests. Reproduce missing keybed
pitch entry through physical input. Set pitch, enable and derive the octave bit using
the existing step protocol. Preserve note-off ownership and cancel tap toggle
after editing. Test both parts, both arp engines and navigation boundaries.

- [x] Observe failing physical-keybed gesture regression.
- [x] Implement input ownership and step assignment.
- [x] Verify real hooks and prior gesture behavior; commit.

## Task 4 — integration (root)

Own `ui_synthone_controls.h`, wheel-specific `ui.c` presentation, suite
registration, documentation and builds. Add named TARGET in a MOD WHEEL bank using
the reviewed existing layout. Merge the workers without changing their owners'
worktrees. Run scoped combined host checks, independent review, and Elite/Pro
native memory checks. Fix justified size excess without cutting features.

- [x] Add route UI regression and implementation.
- [x] Integrate worker commits and verify combined behavior.
- [x] Obtain independent source/visual review.
- [x] Build both models and record exact source, logs and memory.
- [x] Checkpoint source and evidence through the authorized Git route.

## Frozen implementation and evidence

Public implementation: `a161895db982d2bc58e0f559e95b0bcbba2c8974`, full tree
`6802338aafc41a6d5cb7c8997710047bb949f58c`. The integrated host checkpoint
`218e4317` has the identical full tree. All 18 selected suites pass. Elite and
Pro builds pass the original budgets; both final ELF transfer audits pass.
Both exact-source strict/no-skip 24-second emulator runs pass after a preserved
incomplete concurrent attempt and an unchanged-runner serial retry.

The accepted wheel path is **MODULATION → MOD WHEEL → TARGET**. Synth One uses
the existing OCT+ bit for the upper keybed octave. Detailed behavior, exact
receipts, visual review and reproduction commands are retained in
`docs/engineering-delivery/s1-wheel-arp-step-20261130/README.md`.
