# Synth One wheel, sequence playback and step entry

## Requested result

Synth One presets use their original mod-wheel assignments. The player can change
the destination and save it with the sound. Presets with an arpeggiator play when
triggered by the arrangement sequencer. Holding an ARP SEQ step pad and pressing a
key sets that step's pitch.

## Source and boundaries

Start from `f52b50459626f3bf5e0c24dced773b858638b1ab`, which contains the recent
performance-pad, wheel readback and shared piano-roll changes. Preserve those
changes and the consolidated Synth One direct editor, idle work and playback UI.
Use an isolated branch; do not edit the existing task's worktree. Root integrates
three independent workers and obtains independent review after their changes.

The maintained workflow was read at nightly
`2dd06b46ff037f858765ddf40275d8da02a9066c`. Development checks apply. No device
write, production promotion, public installer change, force push, GitHub Actions,
PSRAM, removed arp, reduced voices or weakened memory thresholds is authorized.

## Decisions

Use the existing compact Synth One edit/snapshot/project protocol for the wheel
destination. Preserve the original three preset routes (cutoff, LFO 1 rate,
LFO 2 rate) and their control scaling. Offer OFF and meaningful continuous
parameters as custom destinations. Changing a route alone must not change the
destination's sound value; the next real wheel movement takes control. Wheel
movement is a performance input, not a destructive rewrite of the saved preset.

Add a MOD WHEEL bank with a named TARGET control beside LFO 1 and LFO 2, in the
renamed MODULATION section. Keep all sixteen top-level sections and at most three
banks in each. Reuse the direct editor and display the originating bank and
parameter together, such as FILTER CUTOFF or LFO 1 RATE. Show OFF explicitly.
Changing the destination must not change its current sound value.

Route arrangement input into Synth One's arp only when the configured arp needs
it. Preserve source/channel ownership, note-off and stop/restart behavior, ordinary
non-arp playback and the other engines. Reproduce the actual failure in the
shipping compact engine profile, where the original internal sequencer is absent.

For keybed entry, reuse the ARP SEQ roll's C3/MIDI48 display reference. A key sets
the pitch from that reference within the existing representation and enables
the step. Synth One uses its existing OCT+ flag for offsets +13 through +24;
lower pitches clear it. SuperJ6 stores the offset directly and clears OCT+.
This represents every default keybed note, MIDI36 through MIDI72, accurately
without widening the stored per-step offset. Out-of-range shifted octaves clamp
to the supported range. Consume the editing key's matching
release. The gesture must not create a live/REC note, toggle the edited step off
on pad release, or leak its owner across a part/page/preset change.

## Alternatives considered

The first rendered wheel bank was the fourth row in LFO ROUTING. Independent
pixel review found that this compressed its twelve existing route controls until
their glyphs and values overlapped. Moving the wheel next to the two LFO banks
retains readable three-row layouts. A single combined destination name also
removes the initial collision between the TARGET label and bank caption.

The initial gesture draft always cleared OCT+ and clamped Synth One at +12.
Input review found that this lost the upper octave of the normal 37-key bed.
Using the existing octave bit preserves the requested pitch and storage format.

A global cutoff wheel would lose the original preset assignments and custom
mapping. A separate modulation subsystem would duplicate saved state and add
memory cost. The existing patch protocol is the smallest coherent route.

Changing every engine's arp input policy would exceed the observed Synth One
failure. Keep the sequence-input change scoped to Synth One and prove its source
ownership. Keep the current relative arp sequence format instead of silently
changing old presets to absolute MIDI pitches.

## Acceptance

- Actual physical wheel and MIDI CC1 change the selected Synth One destination
  on either part; factory default, OFF, custom routes, knob takeover and saved
  project round trips are covered.
- A sequencer-triggered Synth One arp produces repeated/pitched audio events;
  short gates, stop/restart and live plus sequence input do not leave stuck notes.
- Hold-pad/keybed edits reach the real engine and match the displayed pitch;
  tap toggle, knob editing, part ownership and note-release behavior remain valid.
- Focused regressions fail on the baseline and pass on the combined candidate.
  Independent review and both native model memory/build results are recorded.
- Hardware feel, device acceptance and zero-dropout full-arrangement performance
  are not inferred from host tests or compilation.
