# Dual #827 exact backend entry and native publication timing

Repeat the retained grouped image and fixtures from the preceding
dual #827 performance receipt. During the 4.4–6.2 emulator-second
window, the existing read-only native S1 backend-entry compare saw
202 valid Pro spans and exact equality in all 202, including all
184/72/256 frames of the peak causal refill e378. This compares the
actual ordered backend calls, both DSP objects with the known ownership
pointers normalized, and separately backed Room and delay histories.
Neither #827 lane had ARP enabled in this fixture. Do not generalize
this result to different presets or to paths outside the observed window.

Both board stage replays and the Pro entry observation each matched
their unobserved outputs byte-for-byte across PCM, independent DMA
events, final RAM and virtual NOR. A stage logger publication is later
than the native wrapper entry by less than 10 microseconds in each
joined peak span, not the same instruction. The join checks uniqueness,
ordered frame counts, expected epoch timing, and three exact entries.

Neither board meets the release gate; this is causal evidence, not a
reuse implementation. A same-route reuse can only remove the time
between the first valid result and the other lane's consumption,
after the first team's required output is ready. Any stronger reroute
must certify admission before changing drum ownership and must not
allow a late mismatch to serialize two renders. Keep independent
ARP/MIDI, no locking/waiting or latency, and all original mixing.

Use the previous entry observer and its env switch FM1_DNBOX_PAIR_ENTRY
for the same Pro binary. Use the lines of model.words as the source
of the ordered address:width list for FM1_DNBOX_STAGE_WORDS, and run
pair-callback.py against the stage logs. The receipts report timings
from the ordinary witness, not from a simulator with an altered clock.

An independent source and trace review bounded the unchanged-route
reuse before any copying or admission cost. Sum B's ready time
minus A's pre-mix ready time across all three spans: 1,061.960
microseconds Elite / 1,079.310 Pro. Even that optimistic bound only
brings the peaks to 12.425 ms / 12.431 ms, short of 10.809 ms.
The real post-A-mix opportunity is smaller. The analogous live
dual #900 bound remains 858.526 microseconds, also insufficient.
This rules out same-route duplicate elision as the complete solution;
an earlier certified schedule or less synthesis work is still needed.

The narrow no-wait experiment would let B start ordinary work on time
and poll only at existing tile boundaries for A's already sealed output.
Only with strict equality and a pre-mix PCM snapshot could B discard the
remainder of its private DSP and commit A's logical result with B's own
storage pointers. Do not use A's in-place mix planes as the snapshot, or
borrow scratch without a separate lifetime/stack proof. This is a
possible incremental test, not a route to a pass by itself.
