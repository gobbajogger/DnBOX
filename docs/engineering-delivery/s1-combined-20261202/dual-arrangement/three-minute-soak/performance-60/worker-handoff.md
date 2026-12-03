# Exact callback/worker handoff for Pro refills 339 and 340

On the exact one-minute baseline, strict observed DMA and MIDI matched
through edge 342. The observer pass watches known mailbox and callback
fields on the unmodified ELF.

    python -B profile_refill.py performance-60 340 --handoff > handoff.json
    python -B summarize_handoff.py handoff.json performance-60/dma.jsonl.gz

| Refill | Guest callback | Render stretches | Measured render | Result |
| --- | --- | --- | --- | --- |
| 339 | 336 | 256 + 256 | 11.160 ms | 4,096 B; finished 436 µs before flip |
| 340 | 337 | 12 + 244 + 256 | 12.143 ms | 2,048 B; finished 540 µs after flip |

The final FX work was published 978 µs before the clean flip, but only
0.715 µs before the failed flip. Publish-to-done itself was nearly flat
(499 vs 496 µs). The available slack was spent upstream: the 909-to-808
and Bass A-to-B stage completion intervals grew by 395 and 308 µs across
the 512-frame callback, respectively. These stage intervals combine
parallel rendering, synchronization and downstream mixing, not exclusive
808 or Bass B execution. The worker plan mask was 10 in both. The
short 12-frame stretch came from the event-aware render path; the trace
does not identify the event type. It is not safe to drop or round it.

The result rules out an unusually slow final FX mailbox transaction for
this miss. Test ways to start the tail sooner while retaining sample-exact
event boundaries and mix order. First measure the split path and the
808-to-Bass sequencing on additional failing and clean callbacks.
Preserve bit-exact render and check the full one-minute workload; no
fixture-wide or hardware improvement is claimed. Mailbox store snapshots
lack writer/core PC; acknowledgement timing is observed, not charged CPU
time.
