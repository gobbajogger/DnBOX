# Passing 24-second direct playback with all 906 entries addressable

Build the seeded native profile with both patches in order. Stage the
authenticated replacement pack and the heavy fixture with `--mixer-delay 85`.
Replay offset 0 for 24,000 ms on the public eight-tick witness from bb3173f,
then run `fixture/replay_clock.py` with coverage start = 1000 ms and
nonzero-after = 6000 ms. The receipt stores hashes and counts, not audio
or NOR files.

Elite: 9,984 µs peak, 2,006 scored refill deadlines, no failures.
Pro: 10,030 µs peak, 2,006 scored refill deadlines, no failures.
Both verified the authored Synth One ARP, Delay and Room, Chicago, BREAK,
all 11 rows of each drum kit, and active global mixer delay. No guard
activation, late refill, incomplete refill, or active bank writes. No added
queue. Both NOR inputs were unchanged. There were 1,551 non-silent loaded
DAC halves per model after six seconds.

This is one sustained phase at send 85 per board, not the full matrix. The
heavy project uses the standard 44.1 kHz test BREAK; the separate storage
smoke verifies all five original 22.05 kHz assets in place. The legacy bank
was not mounted. No production installer package or device test. The live
nightly remains unchanged.
