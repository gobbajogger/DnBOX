# Known heavy-playback case manifest

This release checklist contains **160 board/workload rows**:
110 short rows for the 54 selected single presets on both models plus Chicago + #827 (reverse routing);
32 short rows for held and authored-ARP pairs; and eighteen separate
offset/long controls. Earlier results are baselines only. Add other
previously tested heavy workloads if recovered, and add phase, tail,
restart or retrigger cases before final qualification. Do not remove
a required case merely because it failed. All 906 programs are still
screened on the host, which is separate from native qualification.

The historical single-only exporter silently skipped missing proofs.
`audit.py` fails on missing, duplicate, out-of-manifest or stale receipts,
bad workload readback, insufficient witness coverage, shortened runs,
any deadline failure, CPU guard activation, XRUN or failed DMA edge.
Run `python3 -m unittest -v test_audit.py` for the gate self-tests.
A positive synthetic gate test is **not** a native pass.

After fitting the exact joined candidate, the runner must produce
valid JSONL receipts from the actual native load checker and independent
DMA scorer. Each receipt identifies case, model, duration_ms, phase_ms,
elf_sha256, runner_sha256 and fixture_sha256 (the immutable project,
MIDI tape, content seed and arrangement specification, before model
firmware is applied). It records load_verified, dma_refill_verified,
dma_scored_halves, the observed witness_clock_hz and witness_end_tick,
peak_us, guard_activations, firmware_xruns and dma_failed_edge_count.
Pin the final Elite and Pro ELF hashes, runner hash, fixture hash by
case and manifest SHA-256 in JSON keys `elf_sha256_by_model`,
`runner_sha256`, `fixture_sha256_by_case` and `manifest_sha256`.
Then run `python3 audit.py known-cases.json pins.json receipts.jsonl`.
One final joined candidate must pass all rows; the gate does not
prove sound or firmware fit beyond the input receipts.

The added rows cover #867 + #900, Chicago + #827 (Synth One on B),
and #607 + #518 for 24 s at phase +5 ms with six held notes **per lane**.
Do not use the three-held-per-lane fixture denoted by `-six` for this
last case. Authored ARP rows require actual firing and planned held
inputs; use case-specific sounding overlap evidence before claiming
sounding polyphony. The 360 MHz direct runner witnesses at 2.88 GHz.

The four further rows recover historical phase-zero three-held-
per-lane workloads without replacing any longer or 12-voice cases.
`strict_witness.py` binds output hashes and requires exact direct
cadence, a single initial arm, full PCM halves and requested run
length before invoking the existing independent DMA scorer. Run
`python3 -m unittest -v test_audit.py test_strict_witness.py`.

The four latest rows restore 24-second, +5 ms cases on both boards: six held per lane on #657 + #900, and six held on #827 paired with Chicago. Each requires at least 1,950 scored DMA halves. The shorter, reverse-order and phase-zero controls remain required. The new manifest SHA-256 is `17dd94938c242ed19f61f18098ef98e544f13ff3de7ffc95f4a0082f591a9e0d`. Historical receipts never substitute for the final candidate; pin and replay these rows on that candidate.
