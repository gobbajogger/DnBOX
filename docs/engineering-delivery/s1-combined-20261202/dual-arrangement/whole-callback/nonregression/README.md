# Exact native candidate comparison (never a release gate)

This is a paired non-regression preflight. It requires 38 paired rows:
both models for known short/long 6-voice Chicago, selected-idle,
12-voice dual #827, two authored ARP cases, and three unlike wet pairs
in both lane orders, both orders of 24-second #656/#627, short held #657/#900 in both lane orders, short held #867/#900, and 24-second #657/#900. These cases have existing diagnostic performance/load
observations; this does NOT imply complete matched PCM/state, callback,
presentation event or layout artifacts in the current stash. No row is
dropped to make incomplete evidence pass. The separate 182-row release
and trusted clean-native parity gates remain unchanged.

Inputs to compare.py: matrix-178 known-cases.json, comparison pins JSON,
baseline JSON array, candidate JSON array, existing strict_witness.py,
existing dma_score.py, and existing audit.py. Pin their raw SHA256 bytes.
The two arrays contain one record per case/model, with top-level case/model,
receipt, artifacts paths and artifact_pins hashes. Receipt includes the
existing field spellings and adds programs, abuf_address and state_schema_sha256 and build_recipe_sha256;
structured native load is mandatory wherever matrix-178 already requires it.
Attach the exact ELF file under artifacts. Pin each side's different board
ELF, runner, and each case's immutable complete fixture. Ensure the fixture
digest includes actual project object/order, MIDI events, content, cadence and
arrangement workload, not just the preset names.

The raw PCM and DMA are re-read and the existing strict cadence + DMA
scorer is rerun with failed indices. Native callbacks/events/layout state must
come from trusted separately pinned producers, not manually typed summaries.
Expected producer metadata:
- artifacts.events JSON: schema_sha256/source_sha256, case/model/fixture_sha256,
  complete=true, events ordered by presentation sample (and observable tie
  order, event kind, lane, note/state as appropriate). Required event kinds by
  case are independently pinned, e.g. accepted held MIDI and active kit/FX
  for held wet; real accepted ARP note on/off for authored rows. compare.py
  checks identical entire native transcripts, not trigger tape alone.
- artifacts.callbacks JSON: schema_sha256/source_sha256, scored_callbacks
  list for exactly edges 3..N, {edge,render_us,guard_activations,firmware_xruns}.
  Bind exact callback-to-physical-edge mapping; do not assign each guest
  callback merely from host clock. Counts and peak must match receipt, and
  each edge time as well as each row maximum may not regress. No averaging
  or substitution of aggregate percentiles.
- artifacts.layout JSON: elf_sha256, audit_pass=true, audit_source_sha256,
  audited abuf_address, dma_bank_bytes=4096, dma_frames=512,
  audio_queue_bytes=0, delay_ring_bytes=158400, xip_free_bytes>=0,
  pool_margin_bytes>=512, and every additional pinned minimum_reserve key.
  Use existing native linker/transfer audit plus ELF symbol report.
- artifacts.state must be actual approved typed canonical DSP state bytes
  (not raw process RAM, empty placeholders or per-variant data definitions).
  Source approval is external, by pinned common state schema; event and
  callback producers also need exact same-image observer A/A verification.

Comparison pins JSON keys include manifest_sha256, strict_witness_sha256,
scorer_sha256, release_audit_sha256, runner_sha256, build_recipe_sha256 by model (toolchain, flags and ABI without source), elf_by_side
{baseline:{elite,pro},candidate:{elite,pro}}, fixtures by case,
state_schema_sha256, events_schema_sha256, callback_schema_sha256,
observer_source_sha256, layout_source_sha256, minimum_reserve and
required_event_kinds by case. Artifact pins are named <artifact>_sha256
for pcm/dma/events/callbacks/layout/state/elf. Counts and hashes alone do
not verify a compromised or unreviewed producer, so protect the pin set.

A failed pair can establish a diagnostic prefix match only, stopping before
either run's first DMA failure, guard or XRUN (with an extra edge omitted
conservatively). No PCM equality claim past that cutoff. A clean pair compares
every captured byte and canonical state and requires event presentation match.
Insufficient evidence exits 2; measured regression exits 1. Exit 0 means
this paired screen observed no regression, NOT zero-dropout acceptance,
release audio approval or assurance of any unmeasured workload.

Exact aligned pairs report sorted newly failed and recovered physical DMA edge IDs, in addition to aggregate counters; any newly failed edge fails the screen even when the total decreased. Likewise, any matched callback that gets an extra guard or firmware XRUN fails. Nonaligned physical intervals remain insufficient evidence.

Callback records must now carry independently bound raw DMA/PCM, physical arm, actual ELF, fixture manifest and runner evidence. See CALLBACK-PROVENANCE.md. The approved native producer still needs matched raw observer A/A and complete observed timing/callback coverage; do not create metadata after capture or infer an absent audio callback.
