# Pro held #867 / #900: charge the actual wet-guard callback

Passive native emulator instrumentation found the candidate's worst 12.346 ms callback at 4.891330 s, about 749.928 µs after physical DMA edge 360. Use callback flag stores to delimit the work, not the DMA edge as a proxy. Tick window: `14051471923..14087029379`.

Both observers exactly reproduced the uninstrumented candidate's full 5,496-edge DMA trace, PCM hash and timed MIDI dispatch. The independent PC charge pass attributed estimated modeled instruction time inside that same callback:

| Region | Core 0 | Core 1 |
| --- | ---: | ---: |
| `voice_run_generic` exclusive | 3.557 ms | 3.290 ms |
| `finish_room_span` | 0.668 ms | 0.668 ms |
| `phaser_ch` | 0.566 ms | 0.566 ms |
| `s1c_render` exclusive | 0.651 ms | 0.651 ms |
| Whole counted interval | 11.814 ms | 12.062 ms |

Each core called the grouped generic leaf 512 times; 3,072 of 3,072 voice samples took the held tag-3 envelope path. The slow envelope had **zero** visits and does not explain this peak, even though it mattered in the earlier authored workload. The envelope/periodic-control header region `0x0200716e..0x020071c2` accounts for 290.8 µs per core including necessary state work; the actual control tick route was entered 384 times per core. This supports isolating repeated generic per-voice work now, without counting the entire region as potential savings or disabling control ticks.

Emulator charges are not measurements on hardware and cannot be summed across cores to infer wall time. This profiles a single candidate callback, not a musical-state comparison against stock. The 1.537 ms release gap, guard and refill failures are unchanged.

Evidence SHA-256: peak report `76532156c53edcc6049b855fed4b9a57cc693399862c8a4f0efb118d098c34ba`, symbol charge `35b9d9840a6d7ba253db471273ec7b190184b0b81e6f41ecaac7cb08f5ef0039`, compressed PC receipt `b98143fa28584e4656215fc6a44201fb702c6c0050d2348847516f7fe20b1cd4`. See [the held performance comparison](pro-held-crosscheck.md) for the parent replay pins.
