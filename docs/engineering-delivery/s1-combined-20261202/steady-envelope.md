# Stable envelope drive and drum mix experiment

Compare against `00b8c2eade053171a7de3100b6da306d91f5c83d`.
For a generic voice already held in decay, the two envelope drives
are fixed for this render span if both sustain controls are exact
smoothing fixed points. Reuse those products in the same recurrence,
without changing attack, release, knob smoothing, or control ticks.
Inactive generic cache state uses existing prepared-only fields. Share
the 909's kit send/meter pass with the 808, keeping add order for each
audio bus. Both callers use an absolute XIP entry for the shared leaf:
a relative branch from a leased code copy can land in data RAM.

## Native results

Strict 360 MHz emulator, exact same runner SHA, assets, MIDI timing and
full arrangement as the [previous checkpoint](extended-waveform-replay.md).

| 607 + 518, 12 voices, 24 s, +5 ms | Baseline peak | Candidate peak | DMA misses / firmware xruns | Guard | App flash free |
| --- | ---: | ---: | ---: | ---: | ---: |
| Elite | 11,583 µs | 11,327 µs | 0 / 0 | 1 | 12 B |
| Pro | 11,595 µs | 11,335 µs | 0 / 0 | 1 | 20 B |

All 2,004 scored DMA edges in each run passed. The entire candidate DAC
capture matches the baseline on each board (SHA-256
`ecf4ac30ea6f99ae2f94468dd291d44f822337838ec3eef59963de1332d79e66`).
Margin above the existing 8 KiB pool reserve is still 688 bytes on each.
This is a development branch, not a nightly candidate: the guard still
fires and both peaks exceed 10,909 µs. The 867 + 460 short Elite replay
had no dropout but the peak did not improve (11,282 to 11,292 µs), and
guard-on PCM differs. Do not equate that to unguarded sound parity.

## Host equivalence

Use the pinned 906-preset pack and run:

```bash
S1_VOICE_CHECK_SOURCE="$PWD/docs/engineering-delivery/s1-combined-20261202/steady-envelope-state-check.c" \
sh docs/engineering-delivery/s1-combined-20261202/run-moving-voice-check.sh \
  /path/to/baseline /path/to/candidate /path/to/s1-906.pack /path/to/new-output
```

All 869 active generic polyphonic blocks, through live edits to waveform,
semitone, and sustain controls and note release, have identical PCM and
live voice state after excluding only scratch cache fields from the
comparison. SHA-256 `2881faa6de974382650a2d407ee8301151ed631f97203b1802419c909cbddb2a`.
No hardware write or nightly publication.

## Other variants not kept

Static pitch-step reuse lowered the short 12-voice peak to 11,183/11,208
µs with exact audio and no missed edges, but the shifted long Elite
run stopped advancing before the MIDI note batch. Do not use it as
firmware. A combined attempt hit a flash overflow. Compiling the whole
engine for size reclaimed about 2.2 KiB but reset/reconfigured DMA in
both tested arrangements; a native branch audit found many additional
relative transfers outside the copied code when using those flags.
Neither the earlier peer pre-render test nor the isolated kit-mix
short replay materially improved both peaks.
