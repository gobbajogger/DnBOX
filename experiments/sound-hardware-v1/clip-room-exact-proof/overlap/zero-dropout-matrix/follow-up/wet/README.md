# Project-only finishing fixture: heavy Synth One + 808 + 909, with active Delay and Room

This is a new **additional** fixture, not a replacement for the existing dry INIT
load scene or an extrapolation from firmware that forces wet effects with code.
It changes no firmware source, build options, audio quality, sequencer start event,
clock or emulator. Keep the established digest-pinned 360 MHz fallback rules.
The same six held USB MIDI notes and both 16-step kit patterns play. BREAK and bass
sequencer step gates remain off, to preserve the standard qualification scene.

The original compact-program sound cell has 13 editable slots and no project fields
for standalone Delay/Reverb adjustments. Existing project format does however store
the Synth One factory selector. This fixture selects authored **After the storm**,
factory ID 607 / pack index 606; name and exact pack size are validated by the host
generator, and the project round-trips through normal save/load. It is polyphonic
with ARP off; the packed targets enable Room and Delay and set both mixes to 0.5,
Delay time to 1/3 s, Delay feedback ≈0.66475 and Room feedback ≈0.765. It requires the
standard factory pack and fails closed on a hidden fallback to INIT.

`replay-wet.sh REPLAY_HARNESS MATCHED_SOURCE PACKAGE ELF CONTROLLER SEED OUTPUT_DIR`
generates the fixture locally, runs the unchanged strict replay, reports timing and
also reads back the loaded target bytes from the same build. Set `JIELI_TOOLCHAIN`
to the toolchain root. Match the actual source SHA, board, package, ELF, seed and
controller. The offsets are computed by the target compiler from the source and
checked against the ELF symbol size; the reference replay helper's existing debug
receipt ABI should be updated separately if the final source changes that layout.

The fixture's hydration checker validates the selected program, target values, both
wet processors' nonzero internal output/tail state and six real voice gates in the
final unmodified native RAM dump. It exercises whatever Room algorithm is present;
the current comparator uses a compact four-line Room, not verified full Room8.
These are emulator timing/signal checks, not physical-device release qualification.

Verified comparator result: Pro 18,800 µs peak, 336 completed halves, 49 stale
nonzero PCM spans, 50 late flags. This is not a gate pass. Target RAM also
explains the unclaimed voice worker: LCUT and LFENV are both routed through
LFO configuration 3. The current exact split guard intentionally rejects both
because its copied voice workspace does not advance those modulation inputs.
Removing the guard from the render would be an audible behavior change.

Set `S1_WET_CASE=static` for a second authored wet workload: **JEC Atmosquare
Lead 2** (#281 / pack index 280). It has no noise, mono, ARP, or unsupported
voice-modulation routing, enabling a distinct check of whether the exact worker
can participate while wet. Delay is 0.34482756 s at 0.5375 mix / 0.1 feedback;
Room mix is 0.375 with 0.7575 feedback. This adds coverage rather than replacing
the modulated case. No firmware changes in either workload.

Verified static comparator result: Pro 16,093 µs peak, 337 completed halves,
49 stale nonzero PCM spans and 49 late flags. This is not a gate pass. There
were 561 nonzero worker scratch words and no give-up, all eight restricted
modulation routes were zero, and the wet taps for both effects were nonzero.
Both fixture results use the same unmodified, matched package and ELF hashes.
