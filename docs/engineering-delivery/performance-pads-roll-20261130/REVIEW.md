# Independent implementation review

## Scope and ownership

The controls and roll implementations were developed in separate checkouts from
`e7333f30f62628a4b11488e4b177bc8be3321eef`. The coordinator reviewed both production
diffs and actual 240 x 240 framebuffer captures before integration. A separate
validation reviewer inspected the roll fixture without editing its source.

The first integrated source is `f52b50459626f3bf5e0c24dced773b858638b1ab`, tree
`ffa6acd81caf371b56ebafb577fe52fe03280ab2`. This is byte-identical to the local
host-test checkpoint `fdef56f1a4669f485af826413f26b44f168e3f0b`.

## Controls review

- The sound page shares the physical keybed's admission checks. SEQ additionally
  requires FREE PLAY. Recording, held-step editing, ARP SEQ, clip/controller
  ownership, and modal work keep their existing routes.
- The HAL retains press-time release tracking. Its pending-hit token includes
  voice, bank, and a 28-bit selection epoch; same-voice preset or bank changes
  cannot reinterpret an already queued hit.
- Native rates and directions come from the real engine parameters. Unmapped
  valid rates leave all rate LEDs unselected. Arp enable is a separate action.
- Live wheel readback reaches the common value path. Held-step locks and motion
  retain precedence; wheel changes do not write the saved patch. The short
  command publication lock also handles two knob detents before one audio block.
  Parameter commands do not enter the command queue's slow replacement path.
- The actual Miami captures show 25% before the wheel move and 61% afterward;
  light-theme rate feedback and Synth One direction feedback are readable.
  Reusing the existing toast preserves the ordinary pattern/tempo header after
  the feedback expires.

No functional or visual blocker was found in this reviewed control scope.
An additional independent read-only review at `f52b5045` traced the complete
pad-owner comparison under `irq_save`, the press/release ledger, nested edit
holds, successful queue admission before wheel-override release, audio/MIDI
drain order, preset resets, and lock/motion precedence. It found no blocker.

## Piano-roll review

SEQ reuses GEN's existing pitch/time geometry. The root, extra chord pitches,
source-note ties, fractional releases, and page-edge continuations use the same
note coordinates. Slide cues remain anchored to the root. ARP SEQ reads its
engine-owned note data. Chord lane pointers are resolved once per draw and
reused for bounds and note bars.

The coordinator inspected ordinary Synth One SEQ and full-chord dark/light
captures for both synth parts. The keyed grid fits the native display, with
the lower controls and velocity lane preserved. The existing GEN reference
remains pixel-identical for its unchanged monophonic fixture.

The independent fixture review identified four evidence gaps: production cache
behavior; positive ARP pixels and moving/stopped cursors; nonzero patterns with
deliberately distinct peer timing; and musical-data purity before the first
draw and after navigation. The expanded fixture closes those gaps:

- Production small-canvas/tape/thin-raster/DMA flags are asserted; 167 warm
  framebuffer captures match forced repaints and tape rejects remain zero.
- Engine-owned ARP notes, grid and moving/stopped/stale playheads have positive
  pixel witnesses on both parts and in both palettes.
- Selected patterns 7/9 and peer patterns 3/11 distinguish ownership. Peer
  sequencers run at different rates and demonstrably different positions.
- Complete pattern and chord-lane bytes are compared across rendering and
  navigation, separately from intentional edits.

Four source mutations are rejected by their intended runtime markers: missing
SEQ backdrop, root-only chords, wrong-part chord lookup, and a stopped cursor
left visible. Failures caused merely by compilation do not satisfy the wrapper.

No functional or visual blocker was found in the reviewed drawing scope.

## Native acceptance

The first exact-source builds failed XIP fit by 96 B on Elite and 88 B on Pro.
The scoped correction replaces repeated pad-value conversion and inverse
lookup with one table of the existing exact native values. The coordinator
reviewed every table entry and the one-time canonicalization. An exhaustive
0..127 readback/LED sweep passes in all four flag configurations, and the 895
production control checks pass on the correction's exact tree. All four
retained control previews are pixel-identical after the correction.

The table correction saves 128 B in each linker map. Both final public-source
builds at `67688064b1dbc02b4ee5652b57cac03038019ede`, tree
`0b795fad516e0611cc09c89fa44c8e3e14b653a4`, pass: Elite application 552,644 B
with 28 B XIP free; Pro application 552,636 B with 36 B free. Ordinary RAM,
pool reserve, XDATA, FITTAB, and editor tail limits remain unchanged. The
initial fit blocker is resolved; flash headroom is still narrow.

The coordinator also independently read the adapted composer, shared identity
checks, and finite emulator runner. They verify exact source/artifact identity,
preserve the fresh application and tail plus pinned non-application regions,
and derive timing/DMA outcomes from each new capture. The native and composition
receipts pass. Both final 24,000 ms strict/no-skip playback captures pass all
2,005 scored DMA refills with zero late/xrun/guard counters. Peak audio rendering
is 9,832 us on Elite and 9,833 us on Pro, below the unchanged 10,809 us limit.
The coordinator read both final result records, checked their criteria and
source identity, verified the aggregate receipt hash, and inspected the native
Elite LCD capture. Detailed evidence is indexed in `native/retained-evidence.json`.

No physical-hardware, installer, or production acceptance is implied by these
source, host, and native checks.
