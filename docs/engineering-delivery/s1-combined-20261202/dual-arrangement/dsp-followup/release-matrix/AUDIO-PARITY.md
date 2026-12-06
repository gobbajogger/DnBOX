# Supplemental parity audit prototype, 166-row scope

Nothing is installed in the active worktree. known-cases.json remains byte
identical to scope 166 (96d9ceee36f9e2f88f05629d9c97c3341205a7f724a5253bfc37a432280e5b42).
This supplements, not replaces, the strict DMA/cadence witness and unchanged
10,809 µs/zero guard/zero XRUN/no failed edge release criteria.

## Exact whole-arrangement receipt
Run the ordinary matrix audit for performance-only evaluation. Explicit release
audio evaluation is `python3 audit.py known-cases.json pins.json receipts.jsonl
--audio-pins trusted-audio-pins.json`. Output always labels its mode. The extra
pins file has manifest_sha256 and references[case][model], a reviewed full
reference receipt, not generated from a candidate's self-description. Its
source/fixture/native environment and full output must already be independently
approved. An audio receipt uses audio_parity={kind:"native-clean-v1",
reference:<verbatim reviewed receipt>}. No benchmark row may use a short,
shifted, single-lane, dry, guarded or dropout-bearing reference in place of
its exact case. The reference need not meet 10,809 µs just to serve as a sound
oracle if the full same-DMA replay really has no misses or guard, but the
candidate must meet the complete performance gate.

Both actual runs must bind whole 2048-byte stereo halves, original case/model/
duration/phase/fixture/runner, declared private canonical state schema, PCM
and state hashes, independent DMA witness, exact resulting counts and enough
untruncated time. The separate DMA hashes need not match each other: native
scheduling moves write times. Trusted producer should score both full raw DMA
traces with strict_witness.py and bind the raw dac/state/trace files using
measure_artifacts(), after checking state exporter schema provenance. Bind
the byte count to the strict witness result (all observed halves, with
two unscored startup edges for this witness version). This audit consumes
trusted receipts; hashes in untrusted JSON alone cannot verify actual outputs.

Canonical state must describe actual independent lane/effect/sequence state,
with field and type inventory, explicit normalization only of known runtime
pointers/relocations/irrelevant metadata, and full backing histories for
mutable DSP state. Do not hash whole process RAM across different link maps,
arbitrary target subsets, empty or zero-filled placeholders, or a candidate
defining its own state schema. Current tree does not yet supply an approved
cross-ELF canonical exporter or a healthy same-fixture reference for all
166 rows, so no release audio qualification is possible from these tests.

## Isolated deterministic proof is different
isolated_parity_ok can evaluate separately pinned model/leaf diagnostics:
exact executable/comparator/corpus/schema hashes, record count, and independently
measured PCM/state pairs. It does not and cannot substitute for a native
whole-arrangement PCM/state receipt. Do not use a failed baseline DAC as a
whole-run oracle simply because both kernels passed an isolated check.

## Dual #827 workload
Both held-827-827 rows (8.5 s phase 0 and 24 s phase +5) now demand structured
terminal workload evidence using the same layout/ELF/RAM producer as the
earlier selected-idle and wet #627. It verifies both preset identities, exact
six held and active stages per lane, Delay and Room settings and positive
pool bytes, both live 11-row drum kits, both bass peaks and all five BREAK
loops. Retained packed Elite + Pro captures pass this workload test on all
four rows; it says nothing new about their failing timing/DMA. Per-window
audio activity belongs in an additional passive observation, not a guessed
extension field from the terminal dump.

Run `python3 -B -m unittest test_audio_parity test_release_audio.ReleaseAudio
test_audit` here. Red and green logs are retained. Nothing was pushed.
