# Grouping + Room: full Pro #867/#900 one-minute comparison

60 s of heavy guest playback; six active Synth One voices per part, kits/BREAK and complete effects, same authored input plan of 256 dispatched MIDI messages and verified terminal performance bytes. Natural scheduler, corresponding placement-control and candidate, existing Bluetooth image during XIP fallback after emulator startup recovery. No firmware default or release changes.

| | Control | Grouped + Room |
| --- | ---: | ---: |
| Peak render | 13.847 ms | 13.622 ms |
| Independent missed refills | 5,169 / 5,170 | 5,130 / 5,170 |
| Firmware XRUNs | 2,588 | 2,573 |
| Guard | 1 | 1 |
| 15-second missed-refill bins | 1293,1292,1292,1292 | 1285,1281,1281,1283 |

This is 39 fewer independent misses and +225 µs peak headroom. It supports retaining the opt-in grouping, not a 10.809 ms/zero-dropout pass. The DMA arm shifts 81,007 model ticks; planned and dispatched MIDI bytes were checked but rounded dispatch timestamps can move. Do not equate physical refill IDs or attribute a sound change to the DSP from a damaged recording. Input/PCM/RAM/trace hashes and raw boot scope are in the receipts. No NOR erases/programs.

Guest length is 60 s of analyzed minutes (69.2 s total with setup). Host wall times 10:00 and 10:30 in this strict emulator run with other benchmark processes, not the playback duration or a physical result. Reversed-order natural minute is running.
