# Adjacent complete and partial refill comparison

Compare clean e339 (4096/4096 bytes) with following failed e340
(2048/4096). Both use the same Pro ELF, minute tape and NOR and
match exact DMA/MIDI prefixes through their target plus two flips.
These adjacent bank leases are not identical callback executions.
They can contain different portions of work straddling a deadline.

The generic voice loop was nearly flat: C0 876,563 to 876,614
instructions; C1 862,325 to 865,505. Room and phaser were also similar.
Core 1 tom rendering changed 62,128 to 126,483; Core 1 reverb fell
140,335 to 66,906, Core 0 master processing fell 72,637 to 36,540,
and the missed interval included 93,472 Core 0 worker-wait instructions.
Total issued instructions were about the same: C0 +18,033, C1 -18,130.

This points to examining work placement/ordering and the audio worker
handoff, not to an isolated voice-cost spike. Voice remains the largest
common CPU load and still merits reduction. Do not equate reported
instruction deltas with elapsed time, compare unmatched stages as if
work disappeared, or infer a regression from two buckets in one build.
Next: match the actual render/worker/commit handoff to the two DMA
deadlines, and validate both on the same baseline before testing a
placement or timing fix on the full minute.
