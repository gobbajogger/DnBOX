# Ranked source findings and capture derivation

These are source-grounded proposals, not measured performance gains. The current retained baseline is FMAC `e21542a9626c6d1c564fac52948190feb90ffe9d`. Its strict peaks are 12,009 and 12,142 microseconds; the guard-free target is 10,796. Source references below use baseline `base/s1c.c` line numbers. The prior placement profile at 6.0–6.5 seconds is stale for attributing current FMAC overloads; no new profile is claimed here.

## Ranked proposals

| Rank | Concrete change | Grounding and limits |
|---|---|---|
| 1, implemented privately | Share exact generic and prepared control arithmetic in one four-argument protected helper; keep the prepared late-fold/KR16 postlude. | `voice_update_controls`, lines 592–696, is always-inline and currently compiled into both generic rendering and the prepared wrapper, lines 749–772. Current native generic is 2,696 bytes/frame 92. The rejected generic-only outline produced a 1,300-byte/frame-68 control helper, a 1,462-byte/frame-76 generic leaf and retained a 726-byte/frame-64 prepared wrapper. About 590 bytes of that wrapper precede its late-fold/KR16 postlude, although some arithmetic is prepared-specific. Sharing creates a plausible several-hundred-byte recovery opportunity. Runtime mode branches, lost constant specialization, call overhead and tick-stack growth may offset it. No guaranteed byte saving or speed gain. |
| 2, not implemented | Lazily reuse the bandpass resonance-only coefficients under exact raw resonance/sample-rate keys. | At lines 688–691, `bw`, `cc`, `a1` and `ka5` depend on resonance and sample rate; `cut` and `ka4 = -cc * d * a1` remain voice-specific and retain original grouping. Cache only after an actual ft=1 consumer; separate caller/worker-local contexts and disposable rollback state. Approximate cache footprint: two 32-bit keys, three float results and a validity field, about 24 bytes. Actual reuse frequency and native cost are unmeasured. Raw-key handling, aliasing and output mutation require explicit proof. |
| 3, not implemented | Lazily reuse generic semitone exponentials keyed by the original converted semitone integers. | Lines 615–617 recompute the two ratios. #893 has SEMI1=24 and SEMI2=12; #660 has both zero, so this cannot explain a #660 gain. Preserve conversions at the original consumer, lazy initialization, raw-control routing and output-alias behavior. Production NO_SEQ is necessary but does not by itself prove targets immutable during every render. No speculative eager casts. |

No independent cold-code deduplication with a demonstrated 300-byte saving was found. The apparent duplicated SMC grid bodies are mutually exclusive preprocessor branches. Several apparent UI square-root copies already share a small native `fm_sqrtf` body; they do not establish that saving.

The rejected generic-only outline is evidence about code layout, not a retained optimization: total image grew 64 bytes, held generic frame fell 16 bytes, combined generic tick frames grew from 92 to 144 bytes, and both strict peaks regressed (+31/+37 microseconds). Shared-floor also regressed (+54/+13) and is excluded from this experiment.

## Native evidence identities

Paths are relative to `/workspace/scratch/108720a099e0`.

- `recovery-runtime/fmac-native/recovery-fmac-elite/native.map`, SHA-256 `98f380f02145a7ba41b9240f98de2dcb183ed3704369c0b7f9243df6a33e4923`.
- `recovery-runtime/fmac-native/recovery-fmac-elite/voice_run_generic.function.txt`, SHA-256 `3df8bca063fe20497ababee7470999fc9f5bfee01c8cab179c72993634db45fb`. Generic starts at linked address `0x020070ca`.
- `recovery-runtime/generic-control-outline-native/recovery-generic-control-outline-elite/function-extraction.json` records rejected outline helper sizes and stack instructions. Its ELF is SHA-256 `b4e6d165a3121842ef87442db76436c95338af1ffcc3b8b2ee06099689613ea2`.
- Strict rejected-outline reports are under `recovery-runtime/baseline-benchmark/generic-control-outline-elite-p660-owner-b-8s` and `...-p893-owner-a-8s`; peaks are 12,040/12,179 microseconds.

## Existing terminal capture derivation

This describes the existing retained-FMAC capture inspection. Terminal state is not evidence of controls or countdown alignment throughout the render.

1. Use `recovery-runtime/fmac-native/recovery-fmac-elite/symbols.txt`: `original_bass` is at `0x01c61e88`, size `0x29c0`, covering two parts. RAM base is `0x01c00000`.
2. `recovery-runtime/baseline-benchmark/layouts/target-layout.bin`, SHA-256 `dc0e77484c0539922e517cf1e13e20e59a8f5705d4f2015fe5d8f87a8a2d38a4`, contains 17 little-endian uint32 values: part_size, kind, status, arp, program, targets, voices, pool, gate, root, stage, voice_size, voice_count, room_on_id, room_mix_id, delay_on_id, delay_mix_id. Part size is `0x14e0`; targets offset 184; voices offset 840; voice size 184; six voices. Thus owner A starts at RAM offset `0x61e88`, owner B at `0x63368`.
3. Parse the actual source enum at lines 78–85, including its SEQP/SEQOB/SEQON gaps and `PB = S1C_P_PB` (140 from `s1c.h`). Do not infer IDs from UI order. Parse the source `s1c_smap[150]` at line 125. Current value is c[map[id]] if mapped, otherwise t[id]. The full 150 raw target words matched `report.json` → `inputs.authored_parameter_words` in both inspected captures.
4. From the source layout, c has 46 floats, t has 150 floats, followed by sr, port_c2 and two four-float LFOs. Read sr at part+784, port_c2 at +788 and LFOs at +792. Voice kc is at voice+104, corroborated by source layout/native loads.

Capture paths and identities:

| Scene | RAM file | SHA-256 |
|---|---|---|
| #660, owner B | `recovery-runtime/baseline-benchmark/fmac-elite-p660-owner-b-8s/shift0/ram.bin` | `de9594ac38db871a22e58ff5bf1aa700874038923c793eea7e2dc60884f03adc` |
| #893, owner A | `recovery-runtime/baseline-benchmark/fmac-elite-p893-owner-a-8s/shift0/ram.bin` | `242078e8fd24dc024083d81b9505058e18cd44ead5ec223e3898be2ebcd9006d` |

Selected actual parameter words (hex is authoritative):

| Control (ID) | #660 current / target | #893 current / target |
|---|---|---|
| FTYPE (115) | `00000000 / 00000000` (ladder) | `3f800000 / 3f800000` (bandpass) |
| RES (17) | `3f262707 / 3f263540` | `3e807c44 / 3e808e00` |
| LRES (49) | `40000000 / 40000000` (LFO 2) | `40000000 / 40000000` (LFO 2) |
| SEMI1 (3) | `00000000 / 00000000` (0) | `41c00000 / 41c00000` (24) |
| SEMI2 (4) | `00000000 / 00000000` (0) | `41400000 / 41400000` (12) |
| L2I (45) | `00000000 / 00000000` | `00000000 / 00000000` |
| L2A (46) | `3f7ff393 / 3f800000` | `3e029f05 / 3e02a8f1` |
| L2R (47) | `3f000000 / 3f000000` | `3daaaaab / 3daaaaab` |
| LPITCH (57) | `00000000 / 00000000` | `40000000 / 40000000` |
| LDET (55) | `00000000 / 00000000` | `3f800000 / 3f800000` |
| MONO (20) | `00000000 / 00000000` | `00000000 / 00000000` |
| KTRK (149) | `00000000 / 00000000` | `00000000 / 00000000` |
| PITCH_SCALE (145) | `3f7ff393 / 3f800000` | `3f7ff393 / 3f800000` |

Both sr values are 44,100; port_c2 is `3f7ff5b3`; all six terminal voice countdowns are 1. Selected mapped values reproduce themselves under one original binary32 smoothing step `c1 = f32(1-c2); next = f32(f32(c1*target) + f32(c2*current))`. This establishes only their terminal fixed point. In particular, **LRES=2 with nonzero L2A means the effective resonance can still change with the LFO**, so an unkeyed per-render resonance cache is unjustified.

The inspected LFO2 `(ph, sm, o01, o10)` values are approximately `(0.46865985, 0.21905915, 0.60941398, 0.60960364)` for #660 and `(0.55107570, -0.31158683, 0.04390690, 0.91634715)` for #893. This source/capture evidence motivates a raw-keyed cache investigation; it is not a reuse-rate measurement or permission to alter control cadence.
