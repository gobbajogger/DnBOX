# Synth One preset switch after release (Dec 6, 2026)

This is the byte-at-a-time S1 pack decoder optimization, not a change to patch data, audio quality, release handling, clock settings, or deadline. Decode the same MSB-first fields across the split bank, taking as many bits as available from each fetched byte.

## Matched comparison

Reference: `ebdcf116ffdb96ab07b218ee6a85f2ebf6fbb9e2` and the published 0.0.32 Performance package. Candidate changes only the decoder source, built and sealed for both models with PI32v2 LLVM 23.1.6-2, AC79 SDK 1.2.14 and the same actively connected native Bluetooth stack.

The matched emulator replay selected S1 in Bass A and silent Miami in Bass B. JEC Atmostrings 2 (#279): five notes on at audio frame 82432, off at 98816; the normal preset request record for JEC String Machine 2 (#283) was published at 100352 with five naturally releasing voices. Both arms applied in half 384. This is the live-event FIFO and application-request boundary, not a physical keybed capture or pattern playback.

| Model | Preset-switch half | Independent missed refills | Firmware late count increment |
|---|---:|---:|---:|
| Pro | 15.478 → 10.795 ms | 2 → 0 | 1 → 0 |
| Elite | 15.478 → 10.795 ms | 2 → 0 | 1 → 0 |

Aligned by actual application audio frames, the recovered failures are 197632 and 198144. The first 115,712 captured stereo frames before the first baseline miss are bit-identical; the 207 differing frames are exclusively inside the two failing baseline buffers. After those buffers, the captures match again through frame 200703. The SMC connection was active throughout the window in all four arms.

Host tests verified all 906 names and 130,464 ordered parameter writes across contiguous/split banks, exact before/after. The directed 19-bit split-field regression reduced 19 byte lookups to 3 with identical bits and cursor; 1,536 offset/width cases matched. For #283 the instrumented decoder went from 237,933 to 88,968 byte lookups.

Timing receipt SHA-256 `c62d3a85789d21dfec1c966265857b55b59ebe46795a80b6f0428caaaca7f196`; PCM and same-frame DMA receipt `19b57bafb864e6254e4a9cb81b61eb7e7d4ae99d6342eb5cf06c2753d57c338a`. The two exact candidate packages were privately staged for emulator use only.

The margin against 10.809 ms in this nominal emulator configuration is only 14 µs. No hardware run, physical test, complete firmware acceptance suite, full-workload comparison, or Nightly publication is implied.
