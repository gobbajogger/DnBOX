# Synth One: combined idle and heavy-preset checkpoint

This diagnostic candidate combines the settled compressor optimization from
`00c47308` with the heavy-preset improvements at `daf3f3e2`. One quiet-state
scan no longer needs a 16-byte unroll. The cold page-row writer shares a copy
and title update, and the direct-replay FX bus uses the compiler's size mode.
No preset controls, effects, voice caps, flash partitions, RAM reserves, or
release deadlines were changed.

Native 360 MHz direct-DMA image:

| Board | App flash free | Margin above 8 KiB pool reserve | XDATA free |
| --- | ---: | ---: | ---: |
| Elite | 44 B | 688 B | 114 B |
| Pro | 52 B | 688 B | 114 B |

## Paired playback checks

Strict `fm1-live 0.5.1`, source `d4afcda31` with the repository's direct-DMA
witness patches, binary SHA-256
`591ec2546f9a646379d1947e17c386e29822620318ba45e90d5a146c1065785c`.
Staged production assets include the five BREAKs and all 906 Synth One
presets. The playing fixture starts the arranger with both full drum kit
masks, BREAK, and mixer effects. Six-voice cases send three held notes (48,
52, 55) per lane, with paired channel 2/3 note-ons after transport start.
The twelve-voice check sends six held notes per lane. Phase refers to a
common delay on transport and note injection, not emulator wall time.

| Test | Board | Peak block | Checked DMA edges | Failed edges / firmware xruns | Guard |
| --- | --- | ---: | ---: | ---: | ---: |
| 867 + 460, six voices, 8.5 s, phase 0 | Elite | 11,432 µs | 669 | 0 / 0 | 1 |
| 867 + 460, six voices, 8.5 s, phase 0 | Pro | 11,433 µs | 669 | 0 / 0 | 1 |
| 607 + 518, six voices, 24 s, phase 0 | Elite | 9,654 µs | 2,004 | 0 / 0 | 0 |
| 607 + 518, six voices, 24 s, phase 0 | Pro | 9,667 µs | 2,004 | 0 / 0 | 0 |
| 867 + 460, six voices, 24 s, phase +5 ms | Elite | 11,406 µs | 2,005 | 0 / 0 | 1 |
| 867 + 460, six voices, 24 s, phase +5 ms | Pro | 11,415 µs | 2,005 | 0 / 0 | 1 |
| 607 + 518, twelve voices, 8.5 s, phase 0 | Elite | 11,793 µs | 668 | 6 / 3 | 1 |

All four 24-second runs completed without failed edges or firmware xruns.
The DAC hashes matched across boards for each preset pair. The 8.5-second
six-voice DAC traces matched the heavy-only Elite checkpoint bit for bit
(`f68a567d3a0d872d2c6d99430ec04d1bff925ead0869686fef47d20840e687f6`).
Transport-stopped dual Synth One with the master compressor enabled showed
7% on both boards after settling (933 µs latest block), with no guard or
DMA failure. Under the identical Elite replay the heavy-only parent read
9% (1,142 µs); the combined candidate cut 209 µs (18.3%) and matched its
DAC trace, also identical on Pro. This number is from the newer
direct-DMA runner and is not directly comparable to the prior 14% to 11%
test on a different runner.

Host checks: master, stereo, drum-page-contract, ui-shared-parameter-panel,
smc-mode-page and ui-page-wrap passed. In particular, enabled-compressor
quiet spans match scalar processing in PCM and complete compressor state.

## Not release-qualified

The hard six-voice pair remains above the 10,909 µs target and engages
the overload guard. The twelve-voice stress case still drops audio.
Neither an exact-on-host phaser coefficient cache nor a shared angle
reduction was accepted: the latter reduced peaks to 11,271/11,273 µs
while still engaging the guard, and candidate native DAC traces diverged
from the baseline during note arrival. A planner variant moving BREAK
work to the peer was also rejected (11,623 µs and one Elite xrun on the
hard six-voice case). These results are from an emulator, not hardware.
