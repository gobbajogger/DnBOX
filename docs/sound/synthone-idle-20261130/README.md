# Synth One selected-idle CPU fix — 30 November 2026

**Validated production commit:** `0b906ca25fa07c0e96c54f43e82fc23945719f52`.
See [verification.md](verification.md) for the measured results, reviewable patch,
final host/native checks, and remaining measurement limits.

Base: `2743ed2dd109fb4ae555466b6134ef437923bef7`, the current
`lane/integ-nightly-workspace-build` source when this work began.

## Reproduction and cause

Selecting Synth One without playing a note still ran its complete insert-effect
chain for most presets. All 906 installed factory presets plus INIT produced
zero output, but only 37 entered the existing exact silent-advance path. The
new per-preset regression failed on the other 870 patches before the fix.

The eligibility test incorrectly limited the legal 48 kHz crush clock to
22.05 kHz and rejected full-rate delay, stereo delay, autopan, phaser, other
filter types, reverb modulation, and the volume endpoint. It also interpreted
masked, stale reverb mantissas as live audio even when their block exponent
explicitly represented silence.

A second reproduction plays and releases a note. The output and decoded effect
buffers eventually become zero, but filter, phaser, and compressor memories
settle at nonzero IEEE subnormals. In the native factory-0 check they still kept
the full renderer active 30 seconds after release. The six-case settled-tail
regression also failed before that follow-up fix: every state stayed on the
full renderer despite exact-zero output.

## Change

The existing shortcut now admits these blank signal paths. It still advances
parameter smoothing, both LFOs, mono glide, sample-and-hold, pan and phaser
phase, and every active effect-ring cursor in the original sample order.
Full-rate delay leaves its unused decimation counter unchanged. Stereo delay
advances its additional line. Filter types that bypass the delay input filter
leave that filter's coefficient unchanged. Masked reverb bytes are preserved.

Phaser histories require special handling: the first three active zero-input
ticks use the ordinary helper to preserve signed-zero recurrences. Later ticks
only advance phase. A positive-zero feedback guard handles the autopan endpoint
that produces negative-zero left input; independent review reproduced and
resolved that boundary case.

No scheduler bypass was added. The ordinary runtime must keep servicing queued
notes, sustain, shared arp/sequence events, releases, and audible effect tails.
The optimization does not infer silence from the absence of held keys alone.

Once all note/voice, control, decoded-buffer, and history checks pass, the idle
path now clears only nonzero IEEE binary32 subnormal signal memories. Their
magnitude is strictly below `2^-126` (about `1.175e-38`); even the smallest normal
float keeps the ordinary renderer active. All histories are validated before
anything is cleared. There is no elapsed-time cutoff. The range table excludes
control/phase/coefficient fields, compressor gain slots, unused phaser slots,
and inactive delay lines, and it preserves accepted signed zeros. A compact
read-only table lets this fit without increasing RAM.

## Functional verification

The candidate is compared with its ordinary renderer, compiled with
`DNBOX_S1_SILENT_ADVANCE=0`. This establishes identity to the current DnBOX
renderer, not a new comparison with the original AudioKit instrument.

- All **906 factory presets plus INIT** enter the idle path and wake audibly.
  Audio, pointer-normalized DSP state, and all mutable effect buffers match at
  every tested cold-idle, note, damper, release, and restart checkpoint.
- **512 directed cases** cover phaser recurrence signs, pan and phase endpoints,
  control limits, edits, and restart. The same complete snapshots match.
- The **original 694-preset pack plus INIT** is also tested by the ordinary
  registered matrix, so the regression needs no external factory input.
- Whole-engine tests exercise **both bass owners**, first-frame queued input,
  USB sustain, audible tails after voices finish, arp rests, exact event frames,
  and restart. Internal float output, final PCM, events, meters, scope, DSP
  state, and effect buffers are compared.
- Separate residual-history injections require the full renderer for live delay,
  reverb, widening, compressor, crush, phaser, high-pass, and ladder state.
  Masked reverb history is independently required to use the shortcut.
- **69 signal fields** cover 276 positive/negative smallest/largest subnormal
  admissions, 483 normal/nonfinite rejections, and nine live-buffer/ownership
  gates. Rejected guards must leave every DSP state byte unchanged.
- **Six real settled-tail states** (INIT, factory 0, and factory 517 with authored
  effects and with dry controls) enter the production idle path without any
  test-side cleanup. The ordinary renderer supplies each initial state. Each
  comparison covers 8,514 idle frames and 45,408 subsequent note/release frames:
  float audio, both final PCM scales, controls, voice state, all clocks/cursors,
  unused phaser sentinels, and effect buffers match exactly. Only the explicitly
  normalized signal-memory fields are excluded from the state comparison.

Reproduce the focused checks from the repository root:

```sh
sh tests/run_tests.sh s1c-silent-advance s1c-idle-matrix s1c-idle-tail s1c-idle-engine \
  s1c-delay-wrap s1c-delay-live s1c-fx-controls s1c-programs
```

For the installed 906-pack matrix, set `S1_PACK` to its complete 85,380-byte
`s1-906.pack`, SHA-256
`d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`,
and run `sh tests/host/s1c_idle_matrix_test.sh`. The whole-engine runner accepts
`S1_IDLE_PROFILE` for the exact recorded native flags and records the native-only
UI/input/flash-layout flags that the host does not compile.

## Evidence boundaries

Native measurements use the shipping direct-DMA profile, the matched Elite/Pro
ELFs, and the pinned strict 360 MHz emulator with its current DMA observer.
They measure complete 512-frame callback work, not just the Synth One stage,
and do not constitute a physical-keyboard measurement or heavy-scene release
qualification. Native timing, build fit, source identity, and broader-suite
results are recorded with the verification evidence in this directory.

The shortcut remains conservative while any signal history has a nonzero normal
value or any decoded buffer contains audio. A normal compressor detector can
therefore delay idle admission after PCM has already rounded to zero. That is
intentional: this change removes the permanent subnormal stall without adding
an audible-tail threshold or changing normal detector decay.

The original native checkpoint and the later final source have separate
receipts. Host comparisons establish audio identity from identical input
states. The native USB note experiment establishes callback cost, silent-tail
admission, and DMA behavior; its wall-time stimulus has an unresolved audible
PCM mismatch between even the original and cold-only builds, so it is not used
as an audio-identity claim.
