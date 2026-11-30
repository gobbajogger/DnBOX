# Performance pads, live wheel values, and synth piano rolls

## Requested behavior

Restore Miami's wobble rate and shape pads; show modulation-wheel wobble changes
through the same values and glyphs as knob edits; give the other synth engines
useful performance-pad controls; show a proper piano roll on the sequencer pages
for both synth parts. This work starts from consolidated source
`e7333f30f62628a4b11488e4b177bc8be3321eef`, which includes the November 30 Synth One
editor, idle CPU, and playback-rendering changes.

The user request's abbreviated last sentence is implemented through the shared
melodic renderer, covering both parts and all four engines, including Synth One
and SuperJ6. It does not require choosing which two engines the sentence meant.

## Design and source findings

The actual preceding Elite and Pro binaries contain the Miami pad handler.
`division_pad_owner()` nevertheless requires FREE PLAY on both SEQ and PART,
although the physical keybed already plays on PART without that switch. This
extra condition prevents direct performance-pad use on the sound page. The
handler also has an unnecessary dependency on the legacy development flag.

The wheel scanner and MIDI CC1 already reach `mod_apply()` and the runtime
`mod_ctl` value. The screen reads the saved project value. The change should
expose the live value through the existing control readback, while retaining
step-lock and motion priority, stationary-wheel ownership, and saved-patch
semantics. The next relative knob edit should start from the displayed value.

The keyed TB3PO GEN renderer already shares note geometry with ordinary SEQ.
Reuse that approved keyboard, time grid, beat divisions, and playhead instead
of maintaining a second layout. Include stored chord pitches in pitch bounds
and note bars; ARP SEQ continues to use the engine's own steps. Resolve chord
lane indices once per draw rather than scanning the lane pool for each note.

### Pad mapping

Performance pads are active on the sound/PARA page and on SEQ with FREE PLAY
enabled. Recording, held-step editing, ARP SEQ, modal questions, transfers,
controller ownership, and clip mode retain their existing input ownership.
Selecting a rate or direction does not silently enable an arpeggiator.

| Engine | Pads 1–8 | Pads 9 onward | Pad 13 |
|---|---|---|---|
| Miami | Wobble: 1/2, 1/4, 1/8, 1/16, 1/3, 1/6, 1/12, 1/24 | 9–12: TRI, DOWN, UP, SQR | Unassigned |
| Chicago | Arp: 1/2, 1/4, 1/8, 1/16, 1/2T, 1/4T, 1/8T, 1/32 | 9–11: UP, DOWN, UP/DN; 12 unassigned | Arp on/off |
| Synth One | Arp: 2 beats, 1/4, 1/8, 1/16, 1/4T, 1/8T, 1/16T, 1/32 | 9–12: UP, DOWN, UP+DN, SEQ | Arp on/off |
| SuperJ6 | Arp: 1/2, 1/4, 1/8, 1/16, 1/2T, 1/4T, 1/8T, 1/32 | 9–12: UP, DOWN, UP+DN, SEQ | Arp on/off |

Pads 14–16 remain unassigned in these performance mappings. Labels and feedback
must come from the real engine controls. Existing pattern, tempo, transport,
and battery context must remain readable. A queued press must not change
meaning after an engine or part switch, and every release must retain its
press-time owner.

### Piano-roll acceptance

- Keyed pitch axis and 16-step time grid on ordinary SEQ and ARP SEQ for both
  synth parts; preserve existing controls and the lower per-step lane.
- Show every stored chord note, source-note ties, fractional releases,
  accents, held selection, and page/loop continuation cues.
- Keep slide connectors on the anchor note; do not invent per-voice glide.
- Show the actual playhead, including rests, and no playing cursor when stopped.
- Preserve wide MIDI-range visibility, empty patterns, other-pattern/part
  isolation, and engine-owned arp steps.
- Reuse existing R22 geometry and both palettes. No new page or menu is needed.

## Verification plan and delivery boundary

Implementation owners work in separate checkouts. Independent source/design
review accepted the reused presentation and the mappings above. Focused
regressions must fail on the baseline, pass on the candidate, and exercise
physical pad routing, live wheel readback, redraw caching, note data, and real
framebuffer output. Existing wheel, held-note, pad ownership, roll, and relevant
editor regressions remain applicable.

The preceding native build has only 552/560 B of XIP free (Elite/Pro), 748 B of
ordinary RAM free, and 688 B above its unchanged 8,192 B pool reserve. Both
candidate native builds must fit without PSRAM or weakening the 512 B minimum
pool margin. Record exact source and artifact identities, commands, raw logs,
independent review, and measured results here when produced.

This task changes firmware source on an isolated development branch. Physical
device validation, installer publication, and production promotion are separate
states; no such outcome is asserted by this design document.

## Current state

The source changes are integrated. Independent source and native-size visual
review found no blocker in the pad ownership, live control readback, or shared
roll implementation. Wheel-to-knob takeover occurs when the knob command is
published, so multiple detents before the next audio callback accumulate.

The isolated implementations pass these focused checks:

- Performance controls: 895 checks through the real engines and production
  thin/tape renderer, including both voices, wheel/MIDI readback, repeated knob
  detents, locks, LEDs, cache equivalence, and pad changes reaching DSP.
- Pad routing: all four DEV_WOBBLE/ARP_HOOKS combinations under UBSan; sound,
  bank, preset, recording, held-step, clip, controller, and release ownership.
- Existing wheel/navigation matrix: pass, including stationary-wheel and saved
  patch invariants.
- Piano roll: 1,303 ordinary and 1,470 production-display checks, zero tape
  rejects, and 167 cached framebuffers identical to forced repaints. Four
  deliberate regressions fail at their intended runtime pixel witnesses.
- The roll fixture covers all four engines, both parts/palettes, full six-note
  chords, ties and release fractions, nonzero independent patterns, distinct
  peer timing, actual ARP notes/playhead, and unchanged pattern/chord data after
  drawing and navigation.

Baseline reproduction logs establish the missing direct sound-page pads and
stale wheel readback. The existing build-composition suite has three failures
on both the baseline and candidate: two obsolete compact-Chicago header
expectations (Elite and Pro), and an obsolete `-Os` expectation where the
current profile uses `-Oz`. Its pad-related cases pass.

Combined-source host validation, Elite/Pro native fit, and finite emulator
checks remain pending at this source checkpoint. No hardware, installer, or
production pass is asserted.
