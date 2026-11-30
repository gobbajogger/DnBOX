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
rewrites or Actions. Starting source already overflows XIP by 96/88 B; size is
an implementation dependency rather than a passing baseline.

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

- [ ] Observe failing wheel regression.
- [ ] Implement route and default import.
- [ ] Verify relevant wheel and persistence cases; commit.

## Task 2 — sequence arp playback (arp_playback worker)

Own `original_runtime.c` and runtime tests. Reproduce the shipping compact
profile's sequence-input bypass. Correct Synth One arp note ownership and
release routing. Test ordinary patches, arp patterns, short notes, overlapping
live input, stop/restart and both runtime owners. Commit the bounded change.

- [ ] Observe failing real-engine sequence/arp regression.
- [ ] Implement the smallest source-aware fix.
- [ ] Verify affected runtime cases; commit.

## Task 3 — held-step keybed entry (source_and_tests worker)

Own `ui.c` gesture/input sections and gesture tests. Reproduce missing keybed
pitch entry through physical input. Set pitch, enable and derive the octave bit using
the existing step protocol. Preserve note-off ownership and cancel tap toggle
after editing. Test both parts, both arp engines and navigation boundaries.

- [ ] Observe failing physical-keybed gesture regression.
- [ ] Implement input ownership and step assignment.
- [ ] Verify real hooks and prior gesture behavior; commit.

## Task 4 — integration (root)

Own `ui_synthone_controls.h`, wheel-specific `ui.c` presentation, suite
registration, documentation and builds. Add named TARGET in a MOD WHEEL bank using
the reviewed existing layout. Merge the workers without changing their owners'
worktrees. Run scoped combined host checks, independent review, and Elite/Pro
native memory checks. Fix justified size excess without cutting features.

- [ ] Add route UI regression and implementation.
- [ ] Integrate worker commits and verify combined behavior.
- [ ] Obtain independent source/visual review.
- [ ] Build both models and record exact source, logs and memory.
- [ ] Checkpoint source and evidence through the authorized Git route.
