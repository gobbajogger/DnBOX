# Synth One: retain the original route during a two-contact strike

This is an opt-in refinement of `DNBOX_DIAG_S1_IDLE_MIAMI_PEER`. The quiet
lane is identified from its engine kind, not from its current core assignment.
The original route is kept unless all the existing idle, state, span, and mix
guards pass. In particular, a partial SMK key strike keeps the original routing;
only a settled two-contact state enables the one-lane routing alternative.
Targets without a verified two-contact state fail closed.

The route still uses the existing nested voice worker. It does not change note
velocity mapping, audio reduction order, voice limits, Bluetooth configuration,
app settings, or default release flags.

## Verification

- Host: 154,592 contact-state and route-selection cases. 17,373 live-keybed ARP
  host checks also pass.
- Same-image on/off replays for both bass placements on emulated Pro and Elite,
  with the native virtual radio active and five live-keyboard Atmostrings 2
  notes. The controller delivered 358 paired events per run. Each pair verified
  identical accepted note frames and velocities, 144,448 stereo PCM frames,
  raw Bluetooth traffic and flash contents, and zero missed refills/firmware
  XRUNs in 94 matched held refills. Each natural route declined twice during a
  pending two-contact strike.
- Peak refill in this replay: Bass A 4.25 → 3.27 ms; Bass B 4.22 → 3.27 ms.

These reproduce the scoped emulator workload, not physical SMK dropout
qualification. Factory firmware, Nightly, and production defaults are unchanged.

With an actual Bluetooth MIDI note entering Miami while Synth One remains held
(Bass A on both emulated models), the natural scheduler returned its ordinary
mask 4 for all 14 affected spans and did not reapply the special route until
three post-release spans passed. C1 acknowledged every prior job. Pre-transition
split spans did change the running Synth One cost estimate, but did not change
this transition's ordinary mask. MIDI note-on velocities/frames, note-off sets
at their exact frame, all captured PCM and raw radio were unchanged versus
the same-image control; within-frame release processing order can rotate.
No independent misses or firmware XRUNs were recorded.
