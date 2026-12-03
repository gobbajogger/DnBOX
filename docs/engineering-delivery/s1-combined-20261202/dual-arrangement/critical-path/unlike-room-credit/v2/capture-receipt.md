# Actual corrected observer, exact phase-0 Pro #657 + #900

One cached-dependency no-LTO observer link and strict 8.5-second replay
completed. It stayed within the 25 MiB incremental allocation; build and
retained replay together use about 11.4 MiB.

PCM, DMA JSONL, complete NOR and terminal RAM equal the pre-observer
baseline by SHA-256. Independent cadence: 671 edges, 669 scored, 306
failed, 153 modified active banks, first failed edge 322. This is the
same failing firmware, not a firmware improvement.

V2 collected 200 matching actual RAM callback opens, counter advances and
closes, 1,030 synth entries and returns, and matched Room callee entry/exit
for 12,803 tiles, 208 singleton and 499 deferred span calls. 199 callbacks
had Room coverage (half 317 had no Room tiles). All 21 highest-cost
callbacks retained complete marker inventory. None of 1,010 mailbox ACKs
proved C1 was idle: BLE poll stayed nonzero.

For destination C0, zero-handoff optimistic geometric intersection of
C0's actual matching waits, Room readiness, and original join was
689.913–1,288.188 µs across the worst 21 callbacks. The worst callback
(348, 12.884136 ms) had a 1,211.182 µs upper bound. This is capacity
geometry, not a save: the raw C1 timing brackets overlapped at 64
Room-end vs original join events, 62 Room-end vs first consumer events,
and 23 Room-ready vs Room-end events. All worst 21 reject strict scoring.
For example, e348 span 2 frame 176 end→join brackets overlap by 11,277
ticks = 3.916 µs on a 2.88 GHz witness clock. There is neither a measured
positive net gain nor a geometric falsification of the 600 µs hypothesis.

Lossless raw log archived during capture in
`/tmp/dnperf/room-credit-capture-worker/packed-room-frame-noise-pro-p657-900-directpair/room-capture-v2-0-8500/run.log.gz`.
Independent streaming source and decompressed SHA-256 both
`8ffc1f4b935730608fc55ca1418fdadc49163a6d697315df7fe34e0e1ba2f432`.
Archive SHA-256:
`d9147642256d5647322899a3a1ae7f08d7ef9f59153c4443f009472ddbb7bc22`.

Do not classify same-core ordering as unknown merely because shared global
slice timestamps overlap, but do not invent wall-clock times either.
Any future stronger observer needs exact relative execution within each
slice and bounded peer handoff; no further link or replay attempted here.
