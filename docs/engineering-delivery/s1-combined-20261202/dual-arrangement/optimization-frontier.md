# DnBOX full-arrangement optimization frontier

The target remains 10.809 ms, zero firmware overruns, zero incomplete
refills or active-bank writes, and no overload-guard activation on
either board. The verified direct-DMA period is 11.605 ms. Do not rely
on the `dma_late_refills` field alone; there are hundreds of failed
edges with that counter at zero. No extra buffering latency, PSRAM,
tail truncation, quality changes, hardware writes or publication in
this diagnostic lane.

## Order to work in

1. **Split the generic voice cost and then remove sample-rate work.**
   Profile the failing interval, not boot or one attack sample. Bin
   per core into control updates, oscillator morph, FM/noise, and
   filter math using exact linked addresses and both lane orders.
   Measure on stock PCM/witness separately from profiler stepping.
   The generic voice body is about 14% of *each core's sampled window*,
   with another 6% in the oscillator-pair leaf; do not sum those
   percentages across cores. Isolated exact band-pass arithmetic and square-sub sign changes
   did not reduce the 176 overruns on the hardest pair. Both current worst patches use
   non-bandlimited band-pass, and #460 has square sub, FM/noise, and a
   modulated resonance. #867's resonance is fixed. Next admission
   probe: share the two derived band-pass coefficients (a1, a5) only on
   the existing identical-resonance cache hits, retaining the original
   multiply order for a4. Log hits in dense, reverse, and authored ARP.
   Generic cutoff reuse and attack trials are documented in the
   [comparison](README.md); they are not drop-in release fixes.
2. **Bring exact effect work down without changing tails.** The current
   direct profile leaves Room's exact committed-ring lookup off. The closure-corrected
   trial did not reduce heavy overruns; eligibility for larger changes
   still needs measurement. Collect
   a histogram of Room deferral, phaser recalculation, and delay
   interpolation strides during sustained misses. If admitted in
   practice, defer Room when only its own consumed controls are
   bit-stable and keep shared RNG and output alias exclusions; there
   is no need to block merely on an unrelated waveform glide.
   Precompute fixed phaser rate and width separately from changing
   mix/feedback. A bounded delay ratio table is admissible only when
   it reproduces correctly rounded values, with fallback for all
   other strides and pitch edits. Measure rather than assume that
   keeping a running Room block peak reduces the refill spikes: one
   fewer block scan may mean more total operations in the tick.
3. **Stop re-reading unchanged 808 data.** First test a wider exact
   quiet bank tile with all six oscillator phase distances and
   drift/jitter deadlines certified, retaining four-frame and scalar
   fallbacks. Separately test dry+raw-peak pass fusion and fused
   settled-gain kit mixing. Require identical call order for each
   lane/send, exact raw meter and signed-zero behavior, and identical
   complete oscillator, noise, choke/glide, and predictor state.
   Existing 909 carry runs/centered mix and BREAK's shared IMA
   transition table are already in. Do not skip 909 noise-history
   advancement, which future hits consume.
4. **Create placement budget instead of shrinking audio storage.**
   Stock Elite has 76 B between permanent copied code, the 158,400 B
   global delay ring and status; raising the linker limit cannot add
   usable space. A higher-value candidate is moving the cold Delay
   topology handlers and their call closure to absolute XIP entries
   (1,584 B permanent RAM reclaimed in the linked prototype); using
   that space for just the global delay mixer did not resolve overruns.
   Keep the ring and protected margins. Before enabling it, verify the
   relocation audit and actual delay edits, tempo changes and playback
   after the optional RAM lease retires. There is 1,764 B of separate
   app-owned space before the BLE controller boundary and roughly
   2.7 KiB of DNR3-region room. Neither is freely executable; consider
   them only with explicit ownership and native placement proof.
   The project staging/undo buffer and the already compact display
   raster have overlapping lifetimes and must not be blindly aliased.
5. **Schedule only work that comes out of a measured wait.** The
   full previous mixer-tail window is at most 0.524 ms and has been
   ruled out as the primary fix. In the 808+A-on-peer mask (`0x06`),
   the local Bass B wait for Bass A's mix may have room for the
   existing BREAK decode only; keep BREAK FX, addition, drain and
   rollback handling in the original order. In `0x0a`, BREAK already
   overlaps the peer's bass work. Trace there before coding. Another
   possible gap is peer 808 waiting for local 909, but a speculative
   early synth render would need a separate valid ownership/rollback
   proof and the trace must justify it. Do not retry fixed mask or
   mixer chunk retuning to chase peak numbers.
6. **Keep the qualification honest.** Test each isolated win, then
   combine only winners and retest against the same source, timing
   phase, board and witness. Both orders of 460 + 867 at six held
   voices per lane, both native wet paths, both kits, BREAK and global
   delay send 85 are mandatory. Also run authored 35 + 38 ARP/SEQ
   with actual note-fired evidence, plus the separate six-sounding
   Synth One + Chicago arrangement. Before release, expand phase
   offsets and duration, add stop/restart and retrigger tails, and
   challenge the path with bandlimited presets #827, #900 and #657.
   Those are feature-based challengers, not asserted worst presets.
   Check exact DSP-state/PCM parity independently from a DMA capture
   after a deadline has already been missed.

A small favorable number is useful only if it survives memory fit,
audio parity and the full timing matrix. The slowest matched held
refills are still about 2.6 ms over the release target after the best
isolated attack change. No identified single untested change has
demonstrated that much saving.
