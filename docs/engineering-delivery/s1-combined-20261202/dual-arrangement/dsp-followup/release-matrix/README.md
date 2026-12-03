# Known heavy-playback case manifest

This release checklist contains **166 board/workload rows**:
110 short rows for the 54 selected single presets on both models plus Chicago + #827 (reverse routing);
32 short rows for held and authored-ARP pairs, two selected-idle rows,
two explicitly wet #627 rows, and twenty separate offset/long controls. Earlier results are baselines only. Add other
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


The twin #827 controls are distinct. `p827-827-idle-b` uses 8.5 s at phase
zero, program 827 selected and ready on **both** Synth One lanes, six
roots on A only, and silent B. It is not `p827-chi`, and must not use
the dual-held MIDI tape. In addition to the usual `load_verified: true`,
attach the native load checker output as the `load_evidence` object.
It provides the ordered lane entries (kind, status, program and roots),
`peak_909_808_A_B_BREAK`, `triggered_909_808` and `loops`. Require audible
A/808/909/BREAK, all eleven rows per kit and the standard five BREAK
loops; zero is the expected B peak, not an excuse to omit the B
selection/readiness check.

`held-827-827-long-phase5` instead requires six held per lane, 24 s at
phase +5 ms and at least 1,950 scored DMA halves. Both cases need their
own immutable fixture pins. Do not reuse short, Chicago-paired, or
selected-idle receipts for the long case. The 166-row manifest SHA-256
is `96d9ceee36f9e2f88f05629d9c97c3341205a7f724a5253bfc37a432280e5b42`;
historical failing runs justify coverage, not qualification.

### Producing the native load evidence

After replaying the pinned project, content and MIDI tape in the strict
runner, use its terminal RAM and the exact ABI layout and ELF for that
board (the existing 17-word `target-layout.bin` is not an ELF section).
The native producer prints the required `load_evidence` object. Its exit
status verifies workload only, not DMA, latency, or the guard.

```sh
python3 -B native_load_profiles.py --case p827-827-idle-b \
    "$layout" "$elf" "$run/ram.bin" > "$run/load-evidence.json"
# Or --case p627-wet-chi for the separate mixed arrangement.
```

The selected-idle case reuses the same dual-#827 project with the MIDI
tape delivering the six held roots only to A. The 827 catalog number
is one-based; the native stored index must be 826. A and B both remain
ready, with saved Delay and Room settings and allocated state; the end
snapshot confirms six active stages on A and none on B. The `eng_peak`
proof is the held meter from the uninterrupted arrangement (quantized
to 16-bit meter units), not a claim about sub-meter floating-point
samples. Do not reset the project or meter between the arrangement and
the snapshot. The independent DMA witness verifies refill behavior.

The separate `p627-wet-chi` rows pin the UI-authored #627 variant that
enabled saved Delay On, leaving Room on, rather than changing the
original `p627-chi` factory fixture. Known project object SHA-256:
`eb2bf23dbc0ee850b583f418f4e8df08c25b93de8343e0d1beb55bc43a85993d`.
That identifies only the project object, not the full fixture pin
(project + MIDI tape + content seed + arrangement). The load evidence
requires six real active held voices on #627, positive Room and Delay
on/mix fields and delay allocation, ready and audible Chicago, both
kits and BREAK. Existing `p627-chi` rows remain intact.


# DnBOX release matrix candidate: 170 rows

Exactly preserves the first 166 rows from 96d9ceee36f9e2f88f05629d9c97c3341205a7f724a5253bfc37a432280e5b42
and appends two ordered wet fixture cases on both boards at phase zero,
8500 ms, requiring at least 669 independent scored halves. Both require exact
12 held roots/active voices, saved #627 wet levels and unchanged #827 factory
wet levels in correct lane order, positive pools and all five arrangement
meters, 11/11 rows per kit and 5 installed loops. Terminal proof only; does
not imply per-window wet activity, clean DMA or sound parity.

The exact project object hash is separately stored in manifest and required
in evidence. native_load_profiles.py requires --project and --seed-nor for
these rows; it verifies all seven stored project wrappers and payloads against
the original pre-run raw NOR, then emits both hashes. The full fixture hash
pin must still be derived by trusted runner pipeline from actual staged content
seed, arrangement and tape, as for prior release rows. A JSON hash by itself
does not prove actual bytes executed.

    python3 -B -m unittest -q
    python3 -B native_load_profiles.py <same-build-layout> <ELF> <terminal-RAM>       --case p627-wet-827-directpair --project <exact-object> --seed-nor <pre-run-NOR>

The observed failing runs justify mandatory coverage, not successful
receipts. Same 10,809 µs, guard/XRUN/independent-edge and parity rules apply.
No release, no replay and no Git changes were made.

Four new native-load receipts confirm both orders/boards and exact staged project payloads; this is not a release pass. Phase-zero #627 wet A + #827 B: Elite/Pro 12.702/12.668 ms, 348 bad of 669 each. Swapped: 13.222/13.194 ms, 347 bad of 669 each. All four 174 XRUN and one guard. No other qualification threshold changes. Current manifest SHA-256 `3affaf6f9968953a4053a0e3a22da13c881e60a81d03b5f10682ac675c77e227` supersedes the earlier 166-row manifest while preserving its rows.
