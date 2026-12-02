# Tie the #827 profile to the pre-guard refill

A closer Pro #827 profile uses 4418–4431 ms: it starts after the six
4400–4415 ms injections and ends before the separate witness first
guard at 4431.643 ms. The witness guard was instantaneous (96%,
11,251 us). It is not the sustained #900 rolling-threshold case. The
4435–4500 ms capture is valid for active-voice attribution but already
follows the first guard in the witness and must not be used as if it
represented unguarded onset.

Inside the generic body of the 4418–4431 ms capture, the largest named
part is filter/output (3.08% of all core-0 samples), ahead of envelope
(2.61%), FM (2.54%) and control ticks (1.91%). The separate oscillator
pair and shape helper account for 5.88% and 9.15% respectively;
`shape_morph` is the larger oscillator target at this onset, unlike
the sustained #900 aggregate. Room finish accounts for another 7.08%.
These rates describe sampled core time, not saved wall time.

The first guarding half has three render chunks. The last two take
3.892 ms and 4.510 ms from dispatch to Synth One A render completion;
both drums are assigned to core 1. These spans include scheduler
and shared work, not the isolated cost of the voice or either drum.
Do not infer that moving Chicago or a drum to another core buys
that much. The first six voices are installed and all kit/BREAK lanes
are verified sounding in the separate witness.

The same short capture puts 4.68% of core-0 time in `undo_commit`.
The code scans the project on quiet UI frames. This is worth tracing
for memory/cache contention, but the PC count alone does not place
the scan inside the refill ISR or prove a dropout cause. Do not remove
Undo, change gesture timing, or exclude it from the test fixture.

Line lookup inside `shape_morph` attributes more than 3.8 percentage
points of core 0 to function entry/exit source lines 356 and 417,
and 2.09 more points are not mapped to a source line. The explicit
BLEP divide branches are much smaller (0.61% and 0.76%). That is
the reason to test moving the exact kind-0 function body into the
existing oscillator pair, rather than approximate the correction
math. The candidate must preserve kind-0 triangles, the exact
triangle-to-square morph, both edge polarities, and fallback
ordering at large phase steps.
