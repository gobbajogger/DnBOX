# Independent piano-roll fixture review

Read-only review of a frozen working-tree snapshot based on
`e7333f30f62628a4b11488e4b177bc8be3321eef`. This is a single independent source
review, not a new test run, native build, or full multi-agent review. No source
or test files were changed. The live files still matched these frozen bytes at
the final hash check.

## Pinned scope

| Input | SHA-256 |
|---|---|
| `ui_seq_piano_roll_test.c` | `743ac0628439270f27cd1e49e013d06950bbcfe5c0dad7bb45a54f6d56fec657` |
| `ui_seq_piano_roll_test.sh` | `e280529453d1bc8dcbc9db38a9e353dacf79209d59e6e4615aa975e2feb1aae4` |
| `design.md` | `a899688908ea3400c613911b06c42f5e9985d83bd04479513e1cd62b5c9b3635` |
| `ui.c` | `18412918686338ab0d476eabdbe2caf1cfd6032c62d3046562b71c08fb5d4ee6` |
| `ui-pinned.diff` | `341c340744fd55cff46b605b1bcba8a28923dfa115db90b5714578e2de4648e5` |

Original paths and the supporting fixture hashes are in `observed-files.json`.
Use `ui-pinned.diff`: it was calculated from the frozen source. `ui.diff` is an
earlier observation of the working tree and is not the reviewed diff identity.

## Actionable coverage gaps

These are test-evidence gaps, not demonstrated product defects. All four should
be addressed or explicitly left out of the final coverage claim.

### 1. Production cached rendering is not exercised

`render()` clears `cv_tile_valid` and `blit_hash` before every frame (fixture
lines 22 and 23). The wrapper enables compact synth engines and captions but
does not enable or assert the production small-canvas, tape, thin-raster, or
DMA-overlay configuration. The host defaults therefore exercise the ordinary
framebuffer path and forcibly invalidate its cache.

This can miss stale note bars, stale playheads, theme changes, tape capacity
problems, or skipped-band behavior that appears only during normal repeated
production redraws. The new keyed grid and multiple chord bars increase the
amount of drawing, making this an especially relevant gap.

Add a production-profile replay with assertions that `CV_TAPE_THIN` and
`CV_TAPE_DMA_OVERLAY` are active. Compare identical deterministic sequences in
warm-cache and forced-redraw modes; include chord changes, moving/stopped
playheads, both parts, and both palettes. Require zero tape rejection/overflow.
The existing `ui_synthone_tape_test` warm/forced/stale replay is a reusable
pattern, but its sound-editor coverage does not cover these new sequencer
draws. Keep the current precise pixel witnesses as well.

### 2. ARP isolation lacks a positive piano-roll or moving-playhead oracle

`check_arp_isolation()` (line 212) only compares the framebuffer before and
after adding ordinary pattern chord data. It does not require an ARP keyboard,
grid, engine-owned note, or playhead pixel. A blank ARP drawing could satisfy
this check. It runs only in the dark palette.

Use distinct programmed ARP steps for Synth One and SuperJ6, assert positive
key/grid/note pixels, and advance the actual engine hook to two known different
ARP columns. Verify old-column removal and off/stale-head removal. Cover both
parts and both palettes. Existing real-engine ARP tests establish hook/input
behavior, while the fake-hook test establishes a framebuffer difference; they
do not replace a positive oracle for the newly shared roll.

### 3. Both-part loops do not distinguish pattern or playhead owners

`prime()` retains the setup's default selected pattern. The chord-isolation
check adds an adjacent pattern, which is useful, but it never selects a
nonzero pattern. A hardcoded pattern-zero lookup can still pass. The moving
playhead check correctly advances the real engine, but does not deliberately
make the peer part's position different. Both default 16-step tracks can stay
synchronized, allowing a wrong-part playhead lookup to appear correct.

Select different nonzero patterns for the two synth parts, place different
chords in each selected pattern and in pattern zero, and require the selected
pattern's exact notes. Give the peer track a different length/rate and assert
that its step differs at each playhead witness. The current wrong-chord-owner
mutation is valuable; add an ownership-negative for the pattern selector or
playhead selector once those distinct states are in the fixture.

### 4. The no-edit assertion starts after the initial draw and checks one part

`check_basic()` copies only the selected `bpart_t` at line 68, after the first
SEQ render, and checks it after the GEN render. It does not check after the
return to SEQ. A first-draw write, lane/chord metadata write, other-part edit,
or saved sound change would escape this assertion. The intentional held-step
transpose test is separate and appropriately expects a musical edit.

For navigation/render-only scenarios, snapshot the relevant persistent musical
state before the first frame: both pattern parts, chord/motion lanes, and saved
sound data. Compare after entering SEQ, changing between SEQ/GEN/ARP, and
returning. Exclude transport clocks, UI state, and intentional edit scenarios
from that invariant. A new PCM comparison is not required merely to prove the
inspected draw helpers are read-only; existing engine regressions remain useful
when the integrated candidate also changes control routing.

## Established strengths in the inspected fixture and diff

- Positive ordinary-SEQ key, beat, step, note, and accent witnesses run for all
  four engines, both parts, and both palettes.
- Positive six-note chord, fractional release, held selection, and transpose
  witnesses run for Synth One and SuperJ6 in both palettes and parts.
- Page/loop tie continuation, corrupt sparse-lane valid prefixes, orphan ties,
  and slide-to-rest/tie behavior have focused checks.
- The ordinary moving playhead comes from actual `engine_render()` progress,
  includes rests and a 0–127 pitch span, and tests stop/removal. This is stronger
  than a synthetic UI-only cursor check, with the owner/palette gaps above.
- Four mutation checks require the intended runtime failure marker; a compile
  failure alone does not count as rejecting a mutant.
- The inspected production diff is confined to drawing. It reads the selected
  pattern and sparse chord lanes, resolves lane pointers once per draw, retains
  ordered valid-prefix chord semantics, bypasses pattern chords on engine ARP
  pages, and draws slide connectors only for the anchor note. No direct audio
  or musical-state write was found in this diff.

No definite implementation defect was established by this limited review.
Production tape behavior and final native size remain unverified here.
