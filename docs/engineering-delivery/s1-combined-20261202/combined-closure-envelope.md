# Combined call-closure and steady-envelope checkpoint

Parent: `431c616e41aa7d111ff3fd1c8886dd25d24f74e2`. Apply only the two
production source changes from
[`f6b28f8`](https://github.com/gobbajogger/DnBOX/commit/f6b28f868739b7beb5a2cc12fa5bb687f198a598).
The engine size profile and copied-code boundaries are unchanged from
the parent. No preset, voice count, effect, delay capacity, clock, guard,
or deadline changes.

Both board ELFs meet the strict nightly-direct layout check, all 7,001
independently decoded relative transfers, 50,652 bytes of permanent copied
code and 84,736 bytes of delay-backed code. Free app flash is 2,284 bytes
Elite / 2,292 bytes Pro. Margin above the existing 8 KiB pool reserve is
688 bytes on each; there is no RAM growth versus the envelope checkpoint.

## Direct-refill measurements

Pinned emulator SHA-256
`591ec2546f9a646379d1947e17c386e29822620318ba45e90d5a146c1065785c`,
strict 360 MHz, phase +5 ms, 24 seconds, all 906 presets and five BREAKs
staged in virtual NOR, both full drum kits, BREAK, and mixer effects.
See the [reproduction scripts](dual-arrangement/README.md).

| Case | Board | Peak block | DMA edges checked | Bad edges / firmware xruns | Guard |
| --- | --- | ---: | ---: | ---: | ---: |
| 607 + 518, 12 held voices | Elite | 11,327 µs | 2,004 | 0 / 0 | 1 |
| 607 + 518, 12 held voices | Pro | 11,293 µs | 2,004 | 0 / 0 | 1 |
| 867 + 460, six held voices | Elite | 11,265 µs | 2,005 | 0 / 0 | 1 |
| 867 + 460, six held voices | Pro | 11,271 µs | 2,005 | 0 / 0 | 1 |

For each case, the two boards' full DAC captures match the
[waveform checkpoint](extended-waveform-replay.md) bit for bit:
`ecf4ac30ea6f99ae2f94468dd291d44f822337838ec3eef59963de1332d79e66`
(12 voices) and
`6403f222434da3cad55628f68eb885368cd1c9b7827b6e364ee643b0532cbb9f`
(six voices). The [steady-envelope host equivalence test](https://github.com/gobbajogger/DnBOX/blob/f6b28f868739b7beb5a2cc12fa5bb687f198a598/docs/engineering-delivery/s1-combined-20261202/steady-envelope.md)
also matched the host PCM and per-voice dynamic state over 869 active
polyphonic generic blocks with live edits.
These are simulator results, not a physical test or release clearance.
Every long run still engages the load guard once and exceeds 10,909 µs.

## Why the first load guard matters

In a separate phase-0 Elite timing diagnostic,
[the passive watcher](passive-guard-watch.patch) reported that the
combined build entered the guard at about 4,519 ms virtual time with a
10,967 µs block; a later block reached 11,276 µs. A trial skipping a
provably silent generic sub-oscillator calculation did not enter the
guard until about 4,646 ms at 11,046 µs. Although it reduced peak load,
its protected PCM differed, so the trial is not included. Do not equate
an altered guard transition with a proven oscillator-math mismatch or
claim that it has been resolved.

To reproduce the diagnostic rather than the pinned witness score: apply
the small patch on top of the pinned, witness-patched emulator source,
rebuild a distinct executable, and set `FM1_DNBOX_WATCH_WORDS` to the
comma-separated hexadecimal RAM addresses of `x0x_dbg+8` and
`eng_guard_count` from the exact board ELF. The observer reads those
words from host-side RAM between normal execution chunks and reports
changes; it does not change the device state or delivery policy.
