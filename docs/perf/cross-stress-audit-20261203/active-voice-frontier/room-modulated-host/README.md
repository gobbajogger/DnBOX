# Host-only modulated local Room tile handoff proof

Pinned tag33 production `s1c.c` is included unchanged. Run `bash run`
(expected 768 comparisons) and `TEST_BAD_WET=1 bash run` (expected raw
stereo assertion, exit 134). Factory #900 is selected from the real 906
pack and retains its nonzero LRVMIX. The fixture forces already-settled
controls with port coefficient zero and supplies synthetic captured wet
values, not a native performance replay. Pinned flags are listed in
`flags`; GCC ignores a vendor minsize attribute.

The serial reference reuses one eight-word wet buffer. The staged
consumer receives ordered records containing their own wet values.
Both call the actual finish_room_span at the pre-existing tile
boundaries only. Start index is absolute across the original span;
the wet pointer is rebased to the current tile because Room reads
wet_values[j], not wet_values[first+j]. The deliberately bad pointer
reuses the beginning of the complete capture and fails raw stereo
comparison.

Raw stereo including out-of-span canaries is compared on all 768
spans of 32 independently initialized 24-span chains. Each chain ends
with byte-exact full Synth One owner, Room arena and delay spill state.
Coverage: 16/17/20/23/72/184/236/255/256 frames; final short tiles as
small as one; both sign zeros; equal channels and first divergence at
1/7/9; ordered tiles and final mirror only at the original span end.
Admission rejects short or aliased parents, LRVMIX zero, moving
controls, out-of-order records and post-capture control/rate mutations
before any intended progress. Full bit snapshots are a conservative
proof mechanism, not a recommendation for a real mailbox layout.

Limits: staged producer/consumer are sequential on one host, with
synthetic post-delay PCM and captured per-sample wet values. The test
does not establish overlap eligibility or ordering in a native
concurrent producer; no slots, fences, deadlines, timing, EQ quality
changes, or release claims. It does not coalesce original tile calls.
A truly concurrent version also needs a separate ownership proof for
live fields read by finish_room_span and safe immutable tile publication.
