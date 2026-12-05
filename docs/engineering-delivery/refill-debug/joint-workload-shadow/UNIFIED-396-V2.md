# First combined 396 MHz Pro and Elite replay

This is a candidate evidence checkpoint, not a release baseline or firmware promotion. The 396 MHz value is an emulator CPU setting. Audio DMA retained its 11.605333 ms physical-model flip interval; the engineering peak limit remains 10.809 ms.

## Image and match

Vendor source was pinned to `313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2` with the K2 analytical-nearest overlay and its complete prior profile. V2 adds the quiet-interior K0 leaf, the rounded pre-scaled sine table, the generic cold envelope helper, and the two-stage 808 cymbal HP1 path. It uses the existing supported Bluetooth stack. It does not include later scheduler interventions or the staged release/glide/Room changes. Cases below are the same 8.5-second forced-wet test, six sounding Synth One voices per lane, two kits and BREAK, mirrored physical lane order. The scorer checks the independent DMA trace, actual live lane admission, full terminal roots and effect levels, flash unchanged, and the exact runner, image and fixture.

- Pro ELF SHA-256: `596c67946dc9ad1404dbc329dc022159473d558c71196908222ab6f09f99a368`; staged package `d43c84247cc254889b268928e8400147d6439fcfb1758e0c3c5d9b819b5aeca2`.
- Elite ELF SHA-256: `f1ceb46d9c4a2c6d54ae69621379a66c6a10d969cf21b57464951301fdc16e2a`; staged package `2dd9545d8a861ffbb370bb73d6e9fa7733b178cd2e6a5d209dc2a06adc66ed9d`.
- Strict runner SHA-256: `ac20772d0e48c74ef4ac2d98a92a3cf763964ec841c88a5d7119eafa14c91ab0`.
- V1 timing is excluded: placing the sine table first in the data pool moved the base of the lane state observed by this runner. V2 places it at the end of the same nonexecutable pool, preserving `original_bass=0x01c61e88`, `abuf=0x01c484cc`, and all 158,400 bytes of Delay.

| Board | Bass A / Bass B | K2 control peak / misses | V2 peak | V2 independent misses | Firmware late callbacks | Guard |
|---|---|---:|---:|---:|---:|---:|
| Pro | #303 / #649 | 12.488 ms / 198 | 12.286 ms | 84 | 43 | 1 |
| Pro | #649 / #303 | 11.862 ms / 21 | 11.539 ms | 0 | 0 | 1 |
| Elite | #303 / #649 | not paired yet at 396 MHz | 12.284 ms | 82 | 42 | 1 |
| Elite | #649 / #303 | not paired yet at 396 MHz | 11.524 ms | 0 | 0 | 1 |

There were 671 scored halves per run. Pro improvement is the measured whole combination, not the sum of historical changes; this replay does not attribute gains to individual runtime branches or establish PCM equality between builds. The forward Pro first full refill at logical frame 186368 still had only 2,048 bytes before flip 365; the mirror made all 4,096. Both boards still fail the 10.809 ms and guard criteria in both orders. Match the remaining forward failures by musical frame, verify the tail stages and independent DMA on the stressed minute, and finish Elite's paired K2 controls before calling the Elite numbers a gain.

The follow-up candidate retains distinct release-first, fixed poly glide and direct Room state changes, and does not indiscriminately enable incompatible alternative paths or discard a gain for a merely neutral workload. Continue resolving the exact 244-entry playback/build archive, with duplicate deltas grouped and context-specific wins identified, before making a single canonical build pin. No hardware, supported defaults, release or main changes.
