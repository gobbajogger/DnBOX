# Experimental modulated local Room tiles

At both verified held peaks the local Room helper is entered 512 times per core. The existing final-span fast path needs fixed Room coefficients and zero LRVMIX; the previous modulated producer/consumer experiment proved a handoff only, not a production-loop batching win.

This opt-in experiment does not reschedule cores or alter buffering. While the existing fixed-coefficient, 16–256 frame, non-overlapping stereo span admission holds, it collects two existing post-delay output planes and each frame's original rounded wet gain. It runs the original Room tail in ordered groups of at most eight frames and a final remainder within the same render call. The LFO still ticks at its original sample, no future input or new audio block is required, and no effect, tail, deadline or master arithmetic is removed. If controls are moving or planes overlap, the sample-at-a-time path still runs. Non-modulated cases retain the original deferral rule. The consumer selects current-frame wet, not the last LFO value seen; no RNG is deferred on the compiled path. Code deliberately defaults off.

## Host equivalence

Applied only to the 4cd6e9c source pin plus the existing all-in DSP and sine layers, compared macro 0 vs 1 on the same host flags and original 906-preset pack. The full bank stream and directed live-control stream measurements agree in both builds; each digest covers rendered PCM and the fixture's exact typed state. Captures include the archived harness's modulated Room, changing gain/high-pass controls, odd lengths, and aliased output cases. The new path ran **277,236 tiles / 2,189,802 frames** in the bank and **10,206 tiles / 80,948 frames** in the directed set. These are nonvacuous host equivalence tests; neither a target speed improvement nor full release equivalence is asserted.

Reproduce with the [existing exact host fixture](../../../../../s1-combined-20261202/dual-arrangement/three-minute-soak/wet-dependency-guard/native-bandlimiting-cost/check-intedge.c), as a local `check.c`. For admission output only, add the following after the line printing sparse attack admissions in the test fixture:
```c
#if DNBOX_DIAG_S1_ROOM_MOD_TILES
    fprintf(stderr,"modulated Room tiles %u, frames %u\n",dnbox_room_mod_tiles,dnbox_room_mod_frames);
#endif
```
Then use `compare-host.sh` with the prepared source tree and exact pack. Native fit and timing on both placements are pending. Full 10.809 ms/zero guard, XRUN and independent misses are still required; no physical writes or firmware published.
