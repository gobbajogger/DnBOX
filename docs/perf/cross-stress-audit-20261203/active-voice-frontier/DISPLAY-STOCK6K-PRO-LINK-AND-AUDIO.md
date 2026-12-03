# Stock-format 6 KiB display tape: Pro link and first audio control

Three shape-compressed options did not fit the pinned Pro XIP budget: 4 KiB variable-header first target by 672 B, size rewrite by 656 B, and the uniform stored-length 4,352-byte tape by 624 B. No new image linked for those variants.

The separate default-off stock-format 6 KiB cap does not change command encoding, decoder, canonical cache, RGB565 pixels or the scratch algorithm. It compiled and linked on Pro with stock checks, replacing only the Unity object. `cv_store` 11,072 → 9,024 B and the pool 123,984 → 121,936 B, giving **2,048 B measured RAM savings**. The 8,192-byte reserve remains: margin 688 → 2,736 B. XIP 424 → 428 B free; the delay and DMA buffers retain size and location. The FDATA link ID was repacked; FITTAB and XDATA remained byte-identical.

Single Pro 8.5-second light paired playback control with original MIDI delivery: 9.786 → 9.796 ms peak, 0/669 independently failed refills, zero XRUN/guard on both, unchanged NOR after replay, and byte-identical full 1,374,208-byte PCM. These are not release stress results. UI capacity below 6 KiB is only a reached-case projection until the separate stock-cap host A/B; full Clip/long-envelope coverage, Elite link, UI p95/worst and all heavy audio cases are still open. Nothing shipped.
