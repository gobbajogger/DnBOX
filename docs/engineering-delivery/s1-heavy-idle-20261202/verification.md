# Synth One heavy preset and idle follow-up

Baseline: DnBOX PR #1036, `b3251242d354b08c81659ea9bedbbb4c3fbc6b73`.
No polyphony, presets, clock, effects, load-guard settings, banks, or audio
refill deadline changed.

- Reuse the exact oscillator semitone ratios per active span. The two
  selectors are not smoothed. The values are ready before the peer copy,
  after the silent-only exit; this adds no work to admitted idle spans.
- On the generic band-pass path, reuse the exact bandwidth calculation
  only when its input resonance is unchanged. This works with modulation
  and edits, because a changed resonance recalculates both terms before use.
  The low-pass prepared kernel never uses the band-pass cache.
- Zero checks compare all bits. Work on subnormal tails is only performed
  after every old idle guard has passed, and fully clean history is not
  visited twice. There is no persisted idle admission decision.

## Direct-refill measurements, 360 MHz

Rebuilt `fm1-live 0.5.1` from public `d4afcda318d3e66decfc51bf6e24b2272f6bc86b`
and the repository's public-emulator / DMA witness patches, with Rust 1.95.0.
The binary SHA-256 is `591ec2546f9a646379d1947e17c386e29822620318ba45e90d5a146c1065785c`.
Do not compare its microseconds directly to the older ba83317a runner; only
paired results on one runner are valid. Both images stage the same model
controller and exact published 906-preset bank/five BREAK data in virtual NOR.

8.5-second six-voice test (three held notes per lane), 909 + 808 + BREAK and master
effects. The synthetic performance input starts the sequence, then sends the
notes across MIDI channels 2/3 using the same preset and scene inputs on both
variants. The 669 scored halves exclude the two hardware priming edges.

| 867 + 460 | Baseline peak | Candidate peak | Failed DMA edges, base → candidate | Firmware xruns, base → candidate | Load guard |
| --- | ---: | ---: | ---: | ---: | --- |
| Elite | 11,608 µs | 11,468 µs | 1 → 0 | 1 → 0 | 1 → 1 |
| Pro | 11,612 µs | 11,406 µs | 2 → 0 | 1 → 0 | 1 → 1 |

The candidate's two DAC captures match each other. The baseline did not
render a complete DAC bank on the failing edge(s), so the entire recording
does not null against the candidate. This is a dropout improvement on the
defined short case, **not** release qualification. Peaks still exceed the
10,909 µs target; the guard can shorten 808 tails, so it remains a failure
even if all banks are sent. The 12-voice stress, longer runs, shifted phases
and actual hardware are separate constraints, not implied by this table.

On the simpler paired no-BP experiment (same semitone and zero scans,
without history or BP changes), 607 + 518 at three notes per lane was
9,713 → 9,608 µs on Elite and 9,668 → 9,662 µs on Pro. Zero witness-failed
edges and no guard invocations on both models. Baseline/candidate DAC
PCM was byte-for-byte identical. The older runner's more pessimistic
results are deliberately not mixed into this table.

## Fit and audio-state tests

- Exact changed production files linked for Elite/Pro: 12/20 B of XIP free
  and 688 B pool margin each. No RAM layout growth.
- Production host generic voice comparison: both preset and semitone edits
  exercised under six held notes, through release; 869 active polyphonic
  generic blocks, exact PCM and voice-state SHA-256
  `a4207e2237aeb836fbc648d1c01a0f40f77e1501fef79ca8617e1ae13051e8ca`.
  This host comparison has no peer worker. The emulator test exercises the
  actual dual-lane firmware.
- Synth One silent advance and settled-tail tests pass. Stopped-project
  history-only variant has identical silent PCM and a 1.734/1.733 ms snapshot
  on ba83317a versus 1.781/1.777 ms base, with the displayed value still 14%.
- A wider scheduling experiment that reverses more 808 work was not kept:
  in the older runner it raised the Elite 607 + 518 six-voice peak by 61 µs
  versus the matching no-BP candidate. The claim is for that paired test only.
- The archive's placement audit assumes an earlier all-delay-lease layout
  and rejects the unmodified #1036 source first. A diagnostic variant allowing
  the current permanent island still flagged an inherited relative transfer.
  No claim of a clean full firmware gate or a hardware test.
