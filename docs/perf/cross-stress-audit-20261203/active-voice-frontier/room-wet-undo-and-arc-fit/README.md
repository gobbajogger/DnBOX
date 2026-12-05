# Host-only exact private wet undo

Run `bash run` (green) or `TEST_BAD_UNDO=1 bash run` (red expected
assertion: omits exponent restoration). Uses original pinned tag33
finish_room_span with no changes to production. Factory #656 and #627
controls, synthetic stereo post-delay source, stock private wet state,
fixed controls and LRVMIX zero. Source dry and output wet are separate.
Both runs ignore GCC's benign vendor minsize warning.

All 16,480 completed command cut boundaries: 32 state seeds, all
prefix lengths 0 through n on n20/236/256. Includes the final identical
channel mirror where applicable. Snapshot, advance actual kernel,
undo, compare raw entire owner plus arena, widen storage and spare;
rerun full original wet job and compare full stereo PCM bytes and
end state. Includes rk=0/1, coherent partial staging, ring/cursor
wraps, zero/sentinel and nonzero blocks, feedback cache refreshes,
widen wrap, twin/unequal input, and corrupt bn / out-of-range n refusal.

Raw snapshot structure exactly 1,378 B: 236 live typed bytes, 128 B
all staging, 470 B widen, and up to 544 B across four BFP lines.
`n` is external. The restored initial w/rk determines the original
write footprint. Allocator padding, typed ctx or mailbox metadata are
out of scope. No producer writes after snapshot are simulated; assumes
a sealed owner/arena and valid immutable widen configuration. Does
not restore dry state or data erased by in-place wet output. The test
compares state after completed host kernel calls. It neither snapshots
a machine's arbitrary interrupted instruction nor demonstrates safe
native resumption, memory placement, concurrent ownership, CPU budget,
DMA deadline or release readiness.
