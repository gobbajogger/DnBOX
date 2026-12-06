# Stock-format 6 KiB display tape: Elite link and replay

Elite and Pro now both link the diagnostic 6 KiB stock-format tape. Elite saves 2,048 B in the native pool (margin 688 to 2,736 B; 8 KiB reserve unchanged). XIP improves 480 to 484 B. The baseline reproduction matches allocated ELF sections, symbols outside file metadata, app, FDATA, XDATA, FITTAB and package.

Elite #827 + Chicago with original transport: peak 10.095 to 10.103 ms, 0/671 failed DMA and no XRUN/guard in either. PCM differs from the original baseline from byte 659,732 but exactly matches the earlier scalar original-transport render. That is a repeat of the same waveform discrepancy, not a pass or a claim of identical ingress.

Under the alternate host-frame fixture (unchanged requested notes), all six Synth One application indices match the earlier baseline, and all 1,378,304 PCM bytes match. Peak 10.074 to 10.127 ms, 0/671 independent failed refills and no XRUN/guard. Different transport grouping is not ruled out; this is a conditional sound match. No virtual NOR writes after replay. No default or Nightly change.

The completed separate stock 8→6 KiB host A/B now has all 1,400 exact warm/forced RGB565 frame comparisons, 45 raster/SMC checks, unchanged reached DMA batching, and no capture rejects. Highest measured combined tape and scratch 5,366 B, leaving 778 B on these routes. Real Clip and broader UI, hardware timing, and full heavy playback remain unqualified.
