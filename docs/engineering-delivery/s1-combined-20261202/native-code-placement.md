# Keep copied native code closed under relative calls

The arm of the direct render that executes from SRAM uses two copied
ranges. Relative calls from the permanent range must stay in that range.
Relative calls from the temporary delay-backed range must stay in either
copied range. An XIP address outside the source range is not automatically
translated to flash: the raw relative instruction executes against its
new SRAM PC and can branch into data.

Compiling the engine control unit with `-Os` reclaimed about 2.2 KiB,
but the isolated size build reset/reconfigured DMA in replay. The native
audit then showed 31 relative transfers outside the copied ranges. The
new placement keeps the cross-called render/filter helpers with the
permanent renderer and the remaining relative call targets in the
delay-backed closure. It does not grow the RAM regions, remove any audio
code, move a data partition, or shorten the global delay ring. In an
alternate profile using a different code shape, the linker patterns only
take effect where a compiled function with that name exists.

The updated layout checker adds a `--nightly-direct` profile for this
permanent Synth One layout. It keeps the old checker profiles, RAM and
DMA checks, and independently decodes every relative transfer with
both the native toolchain and the emulator decoder. Both board ELFs pass
all 7,001 transfers with no external relative jump. Both retain 688 B
above the 8 KiB pool reserve. App flash free is 2,460 B Elite and
2,468 B Pro, up 2,240 B from the waveform checkpoint.

## Short strict 360 MHz replay

| Presets and held voices | Board | Peak block | Bad DMA edges / xruns | Guard |
| --- | --- | ---: | ---: | ---: |
| 607 + 518, 12 voices | Elite | 11,291 µs | 0 / 0 | 1 |
| 607 + 518, 12 voices | Pro | 11,339 µs | 0 / 0 | 1 |
| 867 + 460, six voices | Elite | 11,264 µs | 0 / 0 | 1 |

All were 8.5 seconds at phase 0, with native audio bit-identical to the
matching waveform checkpoint capture. The two 12-voice captures were
also identical to each other. The guard still fires: the extra flash
room is for the next exact DSP optimization, not release clearance.

Reproduce with the [dual-arrangement scripts](dual-arrangement/README.md)
and the [native layout audit](../synth-one-realtime-handoff/guarded-dsp/realtime-playback/audit-layout.py).
Use its `--nightly-direct` flag while keeping the toolchain and emulator
pins. No hardware test or publication.
