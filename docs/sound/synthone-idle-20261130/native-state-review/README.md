# Native Synth One state review — 2026-11-30

**The existing six-second cold captures preserve the complete Synth One runtime state and buffers.** The existing final after-note capture also preserves every non-history state byte and the complete PCM stream; its only runtime changes are 26 strict subnormal history values becoming zero.

This review read existing RAM, ELF, layout, PCM, and receipt files. It performed no new capture, native build, device operation, or production edit. [comparison.json](comparison.json) contains exact hashes, layouts, pointer targets, clock values, and every differing word.

## Cold idle: original baseline versus reviewed cold fix

The pair is Elite factory program 0, stopped transport, 6,000 ms, 360 MHz:

| Item | Original baseline | Reviewed cold fix |
| --- | --- | --- |
| S1C source SHA-256 | `09aa6fca33544425308a87d441e217b9d46d701c70ac97e1891bff34f78bc7ed` | `b06734013033430a510a6a39a35a669fc95d24da94c67d46bd5e7fd39cdc3b5e` |
| ELF SHA-256 | `a7469a2e24cd5428290c128945655942e6b7d2e32d80b028492dbd00a22c715b` | `84afa8ffa8047be7b13248b43a37df561282278b228604f2e6a72de46875d216` |
| Completed audio halves | 457 | 457 |
| Captured stereo frames | 233,984 | 233,984 |
| Silent-advance counter | 0 | 233,728 |
| RNG word | `0x01234567` | `0x01234567` |

The 2,856-byte S1C core and the entire 5,344-byte first runtime part differ only at two immutable table-pointer words. Their target bytes are identical when read through the corresponding ELF:

| Field / part offset | Baseline pointer | Reviewed pointer | Equal target contents |
| --- | --- | --- | --- |
| `rv.off`, 2356 | `0x0206f3f0` | `0x0206f3b8` | uint16: `0, 368, 800, 1296, 1856` |
| `wid.len`, 2512 | `0x0206f3fa` | `0x0206f3c2` | int16: `31, 73, 131` |

After normalizing those two verified relocations, the full runtime SHA-256 is `b57e6d3cedfb78b6921e25e518164d94ee26c88f536762b84f6614cb64afec7b` for both captures. Every other byte matches, including all 46 smoothed and 150 target parameters, all six voices, LFO states, pan/phaser phases, crush state, effect cursors, RNG, and arp/ownership state. Representative matching clock words are LFO phases `0x3f3cfc1a` / `0x3f0d7f96`, pan `0x3d9540aa`, and phaser `0x3e61a4ec`.

The 470-byte widen buffer, 4,252-byte effect arena, and 2,152-byte spare delay buffer are each raw-byte identical. The 440-byte sequencer state and checked global RNG/arp-clock words also match. Both input projects and the full NOR region from `0x9d000` onward match.

All 457 DMA scheduled edges have a constant baseline-minus-reviewed offset of 10,174 emulator ticks, or **3.532639 µs** at 2.88 GHz emulator ticks. This records a small startup schedule difference; it does not explain the separate USB audio mismatch. At the matched six-second endpoint, it did not produce different DSP or runtime clock state.

## After note: reviewed cold fix versus final cleanup

The existing 33,000 ms Elite factory-0 captures use USB note 60 at 2,000 ms and note-off at 3,000 ms. The final source is `47829f6291290fe999226ee2c0b969bd8259f2a9f5b11544b8f308ddfb6086f6` (commit `0b906ca`); the reviewed source is `b0673401…` above.

Both captures complete **2,784 audio halves**, yielding **1,425,408 stereo frames**. The entire **5,701,632-byte PCM stream is byte-identical**, SHA-256:

`cd3d85db3ec40e6a29657cc02a63a59f225b4d6ce813fe3fb256158672012ae8`

Exactly **26 float words** differ in the full runtime part: 12 phaser history words, four high-pass history words, and 10 compressor history words. Every reviewed value is a strict IEEE-754 subnormal; every final value is positive or negative zero. Each changed word lies within the independently emitted native signal-history layout. There are no other runtime differences, including no changed parameter, voice, RNG, LFO, pan/phaser phase, coefficient, cursor, or arp/ownership word. The widen, arena, and spare buffers remain raw-byte identical, and the sequencer/global state matches.

The reviewed silent-advance counter is **57,600** frames; the final counter is **518,524**. These counters demonstrate additional use of the shortcut; callback timing and CPU conclusions belong to the separate native performance report.

## Interpretation and limits

The cold snapshots provide direct target evidence that the generalized cold shortcut preserves state progression for this fixture. They do not capture the exact DSP entry state immediately before the USB note at two seconds. The older original-baseline-versus-`b067` USB comparison—52,890 differing interleaved samples, maximum difference 328—therefore remains unresolved and outside the equality claim.

The later `b067`-to-final comparison verifies complete native PCM equality for the captured after-note sequence and confines the final RAM differences to the intended strict subnormal cleanup. Coverage is this Elite factory-0 fixture and its existing durations; the separately recorded host matrices cover broader parameter/preset cases.
