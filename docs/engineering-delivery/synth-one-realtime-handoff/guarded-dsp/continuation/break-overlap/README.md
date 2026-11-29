# Original-delay d0 playback: overlap BREAK decode with kit work

Source directly on d0e2d3bca54c8302777eeeaf17a6d7ac9f369607, using its exact reverb and SRAM sine flags. No speculative cache-backed RAM, PSRAM, CPU-clock, or guard-boundary change. Timings below are the fdd1504d fallback emulator's firmware XRUN counts, not the independent DMA figures from the original checkpoint. All replays validated both kits, triggered rows, six held live arp notes, original effects/tails, sample, intact NOR, and matched staged stimuli. No release build or device writes.

The candidate decodes the private BREAK buffer on the main core during the peer kit jobs, only when the original Chicago peer path is already admitted. BREAK effects, mix and buffered MIDI delivery stay in their normal order. The one-byte selector compares also at an alternate replay phase and in the 24-second sustained scene. Use break-overlap.patch before building. Build Pro and Elite with break-flags.txt/settings.json and profiles d0-break/d0-break-elite. Run the matching stage script from this root with the SDK path and DNBOX_HANDOFF set to the prepared fixture directory. The original controller and firmware packages remain outside Git. Each pair changes one diagnostic data byte, not the linked code. Different DMA timing can change physical PCM alignment; equal audio/state at a matched native callback has not been proven.

| Heavy load | Control peak / firmware XRUNs | Early BREAK peak / firmware XRUNs |
|---|---:|---:|
| Pro, 8 s, offset 0 | 15.191 ms / 112 | 14.540 ms / 110 |
| Pro, 8 s, offset +2 ms | 15.811 ms / 113 | 14.823 ms / 103 |
| Elite, 8 s, offset 0 | 15.179 ms / 112 | 14.575 ms / 107 |
| Pro, 24 s | 15.940 ms / 802 | 15.434 ms / 799 |

Keep as a candidate, not a release. The short-run improvement repeats, but the sustained result is still far above both the 11.605 ms refill period and the 10.809 ms engineering ceiling. Both models linked with roughly 2.5 KiB free app flash and 584 B beyond pool reserve. Zero-dropout qualification remains open. Compare matched callback audio and independent DMA after larger combined gains.

## Other attempts on the same user-selected source

- Link-only clustering of selected XIP symbols: 15.199 ms / 113 Pro versus 15.086 / 111 stock. Rejected.
- Move only the prepared Synth One selector inside the existing guarded SRAM island: 15.132 ms / 113. Verified 526 all-inside vendor-decoded branches, 19,500 of 20,352 B protected code. Rejected.
- Stage cymbal ADPCM ROM reads on the existing stack: sound and state match in host checks, but native 15.348 ms / 112. Rejected. The sampled read misses were below 3% of the peer's misses, not the bulk opportunity.
- On early BREAK, 4/16/32-frame publication gives 14.575/14.593/14.769 ms and 110/111/113 firmware XRUNs vs 14.540 ms / 110 for eight. No evidence to move this candidate away from eight frames.
- Passive miss attribution on stock d0 helps target S1 and early Chicago paths, but the old profiling run shifted captured PCM; use directionally only. Do not compare counts to ideal-XIP timing as if it were a configuration that exists on stock hardware.

No verified always-free multi-KiB donor in the reviewed memory map. Project staging is also the undo baseline; the display buffer is already banded and still hosts exact raster and transcript paths. Stream/undo or further display redesign work needs separate proof before reallocation, not an overlay in this build.
