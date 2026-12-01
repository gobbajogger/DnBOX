# Independent fixture review — 2026-12-01

**Result: no blocking findings in the reviewed fixture changes.** This is a source review and focused Python verification, not native timing, audio-parity, full-bank or physical-device qualification. No firmware source was changed and no native jobs ran during this review.

The reviewed checkout HEAD was `2f7df43d8dfbb528d3ff369cf9840a59d58eff37`. The six reviewed files were working-tree changes, including two new Python modules; they are identified by complete SHA-256 hashes in [fixture-review-receipt.json](fixture-review-receipt.json). The receipt also records the unchanged dependencies, observed test output and controller extraction checks. It is separate from the earlier retrieval-only `artifact-index.json`, which remains unchanged.

## Scope and verification

Paths are relative to the firmware repository root:

- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/project.c`
- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/stage.py`
- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/replay.py`
- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/replay-live-arp.py`
- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/parameter_witness.py`
- `docs/engineering-delivery/synth-one-realtime-handoff/fixture/test_parameter_witness.py`

Observed commands:

```sh
python3 -m unittest discover \
  -s docs/engineering-delivery/synth-one-realtime-handoff/fixture \
  -p 'test_*.py' -v
git diff --check
```

All **19 tests passed**, including rejection of every one of 150 independent single-word mutations, a signed-zero mutation, missing/malformed target witnesses, incomplete/out-of-range RAM, invalid clock cadence and incomplete shot coverage. `git diff --check` passed. These tests cover the witness/scoring helpers; they do not run the complete serializer, package staging or native replay. The controller-template addition was separately checked by source tracing and extraction from the actual locally recovered published packages.

## Controller-template addendum

`stage.py --controller-template PATH` selects only the source from which the Bluetooth controller is extracted. The model-specific allowlists retain the original archived template pins and add these exact published 0.0.31 package identities:

| Model | Published package SHA-256 |
| --- | --- |
| Elite | `e1234af807acd0c8720197359b4c469db00bc07cf1afb1b7210f83c45f93e840` |
| Pro | `c4c6d240e0526d6173c972d71263d9f0b2256027ab69a4ea2d994503fc1a120f` |

The additional pins match the existing repository provenance in `docs/engineering-delivery/nightly-20261130/native/package-manifest.json` and its reproduction README. The recovered package bytes independently matched those hashes.

Both packages yielded a **61,552-byte, byte-identical controller** with the unchanged required SHA-256:

```text
a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984
```

For each package, `add_ctl.add(raw, extracted_controller) == raw` also passed. This confirms the decoder/encoder extraction and reinsertion round trip for the two recovered inputs; it is not a candidate firmware build or a native replay.

The actual allowlist and controller assertions were executed in isolation from the reviewed `stage.py`. Each matching model package was accepted. For each model, using the other model's package, changing one template byte, and changing one extracted controller byte were all rejected. These six negative controls are recorded separately from the 19 helper tests.

Source tracing confirms that no other template region supplies the staged image. `raw` still comes from the requested model build. `add_ctl.add(raw, controller)` uses the product and logical image of that candidate package, replaces its reserved controller block and recomputes package checksums. The model build still supplies `xdata` and `fittab`; the supplied seed, fixed factory pack, project objects and sample retain their existing paths and checks. The manifest records the actual template hash and unchanged controller hash.

The checks use the fixture's existing Python-assert convention. The reviewed invocation uses ordinary Python with assertions enabled; `python -O` was not qualified.

## Parameter reference and runtime transformations

The expected 150 binary32 words are captured after the real host runtime factory loader and frontend transformations. Comparison is by words, so signed zero is preserved. The array also includes the engine's derived pitch-factor slot; the claim is exact target-array readback, not 150 independently authored musical controls.

For the held fixture, the post-load input consists of transport controls and six note-ons. Source tracing found no legitimate rewrite of the targets from those inputs. Tempo preparation updates `original_runtime_part.arp.bpm` and the shared arp parameters, separately from `dsp.synthone.e.t`. Applying the fixture's arp on/off choice also updates separate arp configuration rather than the target array. External modulation can change targets, but no wheel or CC modulation event is authored by the held input.

The original 922-event tape was traced against the current UI and default panel mapping:

- `e2` is part navigation. Starting at 909, the first two turns select 808 and then BREAK.
- `SEQ` advances BREAK to its GROOVE page, so `e4:+80` and `e6:+80` edit BREAK complexity and roll.
- Later turns select B then A. `PARA` changes the page.
- Analog inputs 16–19 drive the four faders. Their two banks address five mixer levels, global Room/Delay returns and the master DJF control, not Synth One targets.
- The tape's MIDI messages are note-on/note-off messages.

No target exception was identified from those actions. This is a static trace under the current source/default panel mapping. Fresh native readback must still confirm the actual model, calibration, wheel state and complete tape. If a target differs, investigate the input or reference transformation; do not omit that ID to make the gate pass. The lost historical H26 live-reference hash does not recover its missing RAM bytes.

## RAM and verdict checks

`target-layout.c` defines the parameter offset as `offsetof(original_runtime_part, dsp.synthone.e.t)`. `replay.py` subtracts the guest RAM base from the ELF symbol, adds the selected owner's `part_size` offset, then adds this part-relative parameter offset once. This address calculation is consistent with the layout probe. The new complete 1 MiB capture check and 600-byte witness bounds check are appropriate. A probe built from the matching native flags remains a required replay input; this review did not build it.

The existing wet-effect, six-held-root, both-runtime-owner, 22 drum-row, BREAK, full-tail, guard, peak-at-most-10,809-us and independent DMA-refill gates remain enforced. The public eight-tick clock assertion and cadence/shot-coverage validation strengthen timing evidence. The loaded-silence index correctly starts at complete DAC halves whose beginning is at or after 6,000 ms. Missing or mismatching targets cannot produce a passing verdict.

Accepting factory IDs 1–906 broadens selection; it does not qualify every preset. Existing wet and six-voice checks still reject unsuitable dry or monophonic scenes.

## Supplemental live-arp review

The supplemental runner was added to the independent review after the initial five-file pass. Its changes add the same 150-word, complete-RAM, public-eight-tick clock, full-shot-coverage and loaded-silence checks. No blocking finding was identified in this extension.

The pre-existing live workload is preserved: the original 922-event tape (SHA-256 `d08718b1521119b252b5cca0c5e1db6981ea25a5a0b31b6ead60dceccb3f6271`), plus USB-held notes **50, 54, 57, 61, 64, 67** at `5200 + offset + 3*i` ms, velocity `0x58`. The USB send-log check, `live_arp_held == 6`, `live_arp_has_fired`, owner A/preset 518, and all existing load/tail/guard/timing requirements remain in place. These are note-on inputs and do not add an authored pitch-bend or modulation edit.

The source review now covers `replay-live-arp.py`; its native result remains **NOT_RUN / unqualified**. `replay.py` with the original tape alone does **not** add those six USB notes and is not equivalent to the historical sustained live-arp workload. The final live gate must use the supplemental runner and a matching fresh reference; no live native result is implied by the helper tests.

## Explicit exclusions

No native baseline, callback improvement, zero-dropout result, native whole-bank parity, physical-device test, remote write or publication is asserted by this review.
