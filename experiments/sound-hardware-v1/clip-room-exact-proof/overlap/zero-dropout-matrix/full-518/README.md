# Exact 518 fixture on the pinned stock-clock diagnostic

This experiment is not release qualification. It records source patches for rejecting or extending measured approaches, with no change to the Nightly installer, production firmware, controls, sound settings, or hardware.

## Input identity

The reconstructed normal project objects match the Codex full-mix fixture byte-for-byte: `175ed972310cbbcb1a5df40a4c65209994d44545f87b368ffed1c54ca56e026d`. The 61,440-byte FDATA image also matches: `867381277802511def492ff43db13cc3b59510bc32bc409a49329bda531b7b44`. Template provenance: selected-native/project.c at `873ec0a44a31e497b995c5329d10d225d4f8cf1d`. Both notes and original BREAK bytes are pinned in the staging script. BREAK is the first 88,200 original 44,100 Hz frames of the existing 909FL asset, not generated silence.

This is a portable project/asset match, **not** a reproduction of Codex's timing or firmware binary. The emulator binary is the existing Dot `fdd1504d…` at stock 360 MHz; Codex's independently built executable recorded `02f8ddf0…`. The local firmware control is e00f689d plus the exact diagnostic patch order in ../committed-tiles and its prefill+attack variant at DN_START=1, DN_TILE=256. Evaluation below uses the same project, model-matched controller and companion partitions, event tape and the exact pinned Dot emulator. The #607 two-kit scene remains a separate narrower gate.

Native terminal target state verifies six held #518 gates, finite nonzero Delay and Room taps, Chicago sequence and real DSP control updates, post-note triggers in 11 rows of each kit and BREAK decoder playing the 88,200-frame sample with 10 or 11 actual triggers. These snapshots do not prove uninterrupted activity. Firmware late and audio_xruns share the same counter path. The independent PCM comparison detects **runs** of at least 512 nonzero frames that repeat a prior bank; runs can merge/bookend and are not a DMA write ledger. Neither counter alone constitutes the release gate. The full matrix also requires all scheduled halves completed, independent DMA confirmation, both models, and worst <= 10,809 µs.

## Results

| Diagnostic, full-mix #518 | Peak µs | Firmware xruns | Repeated PCM frames |
|---|---:|---:|---:|
| Control Elite | 23,827 | 158 | 92,159 |
| Control Pro | 23,783 | 159 | 92,160 |
| Pro 909 IMA table | 23,785 | 156 | 92,160 |
| Pro BREAK decoder table | 23,904 | 153 | 92,672 |
| Pro Chicago peer transaction | 21,525 | 171 | 87,552 |
| Pro allow A deferred claim only | 23,802 | 159 | 91,648 |
| Pro A claim + noise/pitch admission (FM still blocked) | 23,900 | 156 | 92,160 |
| Pro A claim + exact noise/pitch/FM routing, 1+5 | 21,554 | 175 | 89,600 |
| Same, 2+4 | 21,428 | 175 | 89,088 |
| Same, 2+4 with exact lower RNG tape | 21,414 | 175 | 89,088 |

On #518, noise, pitch LFO and FM LFO independently block the prior voice worker. Keeping the same ordered RNG stream lets each core skip the opposite group's draws in its own state. It copies only committed upper-voice snapshots; the live owner advances RNG only for the frames consumed, so a timeout/writer failure uses the same serial fallback. The lower tape retains RNG after lower voices and before upper draws. No RNG-consuming FX are compiled into this variant. The initially blocked probe made zero claims; the new variant made hundreds of deferred claims. Claim counts record mailbox admission, not every upper sample completing. Both variants pass 184,864 exact host stereo frames and full engine/arena state including actual program #518, alternate LFO/noise routes, moving-control rejection and all seven worker failure modes. Native repeated PCM changes when missed blocks change; do not infer native byte parity from host results.

Structured whole-kit and mixer work is preserved under variant-* with same-input results. The two-kit #607 Delay epoch cut just 7 µs (16,810→16,803) and unchanged 40 repeat spans/41 late; 143,840 threaded host frames matched, native captured PCM did not. It is not a useful speedup. The 909 precomputed decode saved three #607 stale spans, all before the synth notes, and 5,696 B extra pool usage; the full mix still fails. Do not combine rejected micro-optimizations by adding their savings.

The narrow unchanged-PCM 6,200–6,240 ms profile found S1 voice_run_kr at 29.2% of sampled core-0 residency, versus 7.32% for Chicago-named functions. The separate longer profile altered captured cadence and is not a timing source. Use measured exclusive work and same-mode exact ticks before selecting larger optimizations. The more promising directions are sharing repeated k-rate voice setup and removing serialization without reordering persistent effects, not reducing quality or taking another micro-mixer sweep. No installable build is authorized by these results.

## Reproduction

In an isolated copy of the e00f689d checkout, apply the release, mix, scalar, LFO, and prefill+attack patch series specified by ../committed-tiles/README.md. Then set `JIELI_TOOLCHAIN`, `AC79_SDK`, `DN_SOURCE`, fresh `DN_OUTPUT`, exact model `CONTROLLER` and pinned `EMULATOR`. Run `bash reproduce.sh pro control` and similarly `elite control` in separate output dirs; keep source matches and compare hashes. Use clean composed source per variant. Use `DN_START=2 bash reproduce.sh pro rng-prefill` for the last row. The reproducer refuses differing FDATA, project and emulator hashes.

To reproduce the threaded host check, use the composed source with `split-rng.patch` applied, set `WORK_SPLIT_START=1 WORK_TILE=256` and run `bash host/test.sh OLD NEW` with identical source tree if desired (only the candidate TU gets the flag). Apply `split-rng-prefill.patch` afterward and use `WORK_SPLIT_START=2 WORK_TILE=256 bash host/test-prefill.sh OLD NEW`. All release decisions remain pending; no file here is a firmware package.
