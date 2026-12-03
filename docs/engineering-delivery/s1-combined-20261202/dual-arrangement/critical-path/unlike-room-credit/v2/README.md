# Room observer correction v2

The first replay proved exact guest-hash and DMA parity but could not score
overlap because callback delimiters and singleton pre-call PCs were dropped
by compiled instruction grouping. Its original receipt is unchanged and raw
log is gzip archived; both original and archive SHA-256 have been recorded
and streaming decode was compared byte-for-byte before deleting the plain log.

V2 watches actual callback bookkeeping via
`FM1_DNBOX_STAGE_WORDS=1c7c0e8:4,1c7c0dc:4`. Opening requires the
`in_audio=1` store; closing requires a matching halves increment and
`in_audio=0` store, with no gaps. Negative evidence if these stores are also
unobserved: reject, do not reconstruct them from timer IRQ cadence.

Room observations enter at the actual callee `0200bbea` (alias under
`ffc07e80`: `01c13a6a`), and leave at its sole epilogue `0200c2ee`
(SRAM `01c1416e`). The original caller return address is read from
CPU `rets` at callee entry and must identify only the verified singleton,
8-frame, or deferred full-span calling convention. The stack arguments
are read before the callee updates SP. Normalized events preserve true PC
and caller; the original scorer's keys encode the call path only.
Consumer capture is limited at source to the first sample of each verified
lane plane to avoid disk/log amplification.

No second link or replay has been attempted. New source is generated
with `python build_observer_patch.py /tmp/dnperf/emu > observer.patch`;
three-file application dry-run and two synthetic parser tests pass.
Run the replay only after space is coordinated. `run_pinned_capture.sh`
uses its own v2 output directory separate from the first capture; ensure
`DNBOX_FM1_LIVE` is the patched v2 executable. Use
`normalize_capture.py` then the original `../room_credit.py`.
The first replay's all-nonzero BLE poll observations remain a negative
constraint for the C1 destination. They do not prove C0 availability,
and no positive overlap is currently established.
