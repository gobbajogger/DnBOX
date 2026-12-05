# S1-STRESS-MAX: isolated synthetic workload, v1

A diagnostic project profile, not a factory preset or a firmware change. Start from #637, whose native generic voice cost was the higher of the two measured lanes on #863/#637. Apply two distinct sets of ordinary quantized edits through the shipping patch API; save/reload and compare them exactly. The **906-entry pack remains untouched**. Both placements are generated: A-B and B-A. Neither changes the original 808/909+BREAK arrangement or release gates.

The intended held case combines six S1 voices per lane, mixed band-limited morphs, sine sub, nonzero FM and noise, two routed moving LFOs, ladder filter, stereo Phaser, widening, modulated Room, and short stereo Delay. Some more expensive paths cannot coexist: BP/HP vs ladder, mono vs six direct voices, and ARP versus direct note admission. Sweep them as additional named scenes or verified live edits. Chicago is an alternative bass lane, so a separate S1+Chicago test is required; it is not present alongside the two S1 lanes. Do not equate edited target readback with actual runtime branch activation. Compare measured timings to known heavy factory controls before calling this the worst case.

## Generated and verified

- [Parameter recipe](s1-stress-max-profile.h), [project generator](s1-stress-max-project.c), [host build](build-s1-stress-max.sh), and [readback verifier](verify-max-stress.py).
- 64 edits per lane, 128 exactly match save/reboot/reload per placement. The two overlays differ, and every parameter position and physical value swaps exactly with the lane.
- Rebuilt pack SHA-256 `d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43`. Preflight verifies the real Pro project seeding against the stock firmware. [Expected hashes](S1-STRESS-MAX-fixtures.sha).
- Host verification is not a native maximum, actual real-time pass, or one-minute result. Native 8.5-second trials are queued both placements on both models after the current bank tranche. [Launcher](launch-max-stress.sh) and [independent scorer](score-max-stress.py).

The native short scorer checks all 128 target floats, before-guard actual wet/event evidence where admitted, PCM and independent DMA. Expand to 60 seconds with direct held/retrigger/ARP and actual parameter transitions; require the correct path witnesses, not simply values at shutdown. Record a rejected load explicitly if guard fires before the intended workload.
