# Keep looking past the smaller exact savings

On the local-attack + square-sub stack, two more small experiments fit.
The optimization diagnosis remains open; all changes here are opt-in
patches, not changes to firmware defaults or the installer.

- Partial pitch updates: after the original full control tick in the
  span, fixed neutral key tracking and fixed base pitch allow live
  detune to update oscillator 2 without also rebuilding osc1/sub/FM
  phase steps. Restrict to generic poly and preserve all fallbacks.
  Host exact PCM/voice state/RNG/LFO across 906 programs and 12
  directed programs, including 54 admitted #657 spans after seeding
  the recorded stable pitch value. Use the supplied host script and
  add `-DDNBOX_DIAG_S1_SUBPITCH_CACHE=1`. Pro consumes 144 B XIP
  (436 B left). Paired DAC matches, but #657 + Chicago
  10.923 → 10.876 ms still guards. Dual order #657 + #900 worsens
  13.358 → 13.430 ms and reverse 13.390 → 13.413, same DAC per A/B
  and unchanged 176 XRUNs/352 failed refills per mode. Do not promote
  this patch for heavier playback. Reciprocal multiplication is not
  exact for live FM; actual #657 numerator 671.04248046875 yields
  Q32 step 65353864 by division and 65353860 by rounded reciprocal.
- Meter fusion: on the packed-909 stack, combine raw peak scan and
  settled stereo dry mix for eligible 808 voices. The separate metal
  producer keeps its own meter; mono, moving pan, choke/distortion
  guards preserve the original fallback. All 33,600 full-kit spans
  match exact PCM/buses/full kit state at O0 and O2. Add
  `-DDNBOX_DIAG_D8_METER_FUSION=1`. Elite/Pro #627 peak goes
  11.400/11.403 → 11.333/11.332 ms, still one guard, zero missed
  refills/XRUN. It consumes 112 B XIP. On Elite the guard moves
  4.430817 → 4.546928 s; the first PCM difference is after the
  earlier guard, before the later one. #627 Pro and unguarded #900
  Elite DAC are bit-identical in isolated A/B. No blanket parity
  claim for the guarded Elite capture. Adding separate hardware
  rounded MAC to the settled path saved 48 B XIP but added 8 µs
  on Elite #627 and retained identical DAC. Not selected.
- Combined partial pitch + 808 fusion + packed 909 on both boards:
  #657 + Chicago 10.840/10.846 ms with zero XRUNs/missed edges, still
  one guard. Same candidate PCM across models, not a full parity
  claim against guarded controls. XIP free 300/308 B, reserve margin
  688 B. Neither average-load guard nor whole-scene release gate is
  relaxed.
- #867 + #900 Pro: exact passive observer matches ordinary DMA
  trace, RAM, NOR and DAC. Of 176 incomplete-bank callbacks, 342 of
  353 long spans have B ready after A mix; median +256.39 µs, but
  ideal removal of every positive readiness difference leaves 158
  of 176 above the physical period. Peak edge 378, 5.099 s, chooses
  184+72+256 spans, late after the final global tail. Separate
  5083–5104 ms CPU profile, not used for acceptance, has generic
  voice+pairs at 17.00% of core 0 and 16.81% of core 1 samples.
  Core 1 also sampled a large fraction in the Bluetooth idle-poll
  region: mailbox pointer 0x0208705c and maximum single poll 1,566
  24 MHz ticks (65.25 µs). Do not call the sampled time reclaimable
  or disable BLE. Pursue exact generic synthesis, not another
  shuffle of the same mixer handoff.
