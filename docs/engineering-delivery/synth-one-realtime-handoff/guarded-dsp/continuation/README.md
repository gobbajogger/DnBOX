# DnBOX full-arrangement continuation

Started from the [owner-selected checkpoint](https://github.com/gobbajogger/DnBOX/blob/064728b6fa381deb081ce862f71941c56748b1f1/docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp/latest/README.md). These are virtual SMK-37 results at 360 MHz, 44.1 kHz stereo and 512 frames per DMA half. The physical deadline is 11.605333 ms. The engineering target is 10.809 ms and zero missed refills.

| Run | Peak | Failed refills |
| --- | ---: | ---: |
| Five-peer with live Chicago, Elite held | 14.189 ms | 295 / 612 |
| Five-peer with live Chicago, Pro held | 14.161 ms | 293 / 612 |
| Five-peer with live Chicago, Elite live | 14.984 ms | 232 / 612 |
| Five-peer with live Chicago, Pro live | 14.984 ms | 232 / 612 |
| Five-peer with live Chicago, Elite sustained live | 15.822 ms | 1,611 / 1,991 |
| Five-peer and exact global reverb, Elite live | 15.072 ms | 230 / 612 |
| Selective fixed SRAM placement, Elite live | 16.329 ms | 237 / 611 |

The sustained run missed all 344 refills from second 12 through second 16. The best live result remains 4.175 ms above the engineering target.

## Reproduce the five-peer build

1. Apply [stock-delay-five.patch](../latest/exact-pool/stock-delay-five.patch) and then [five-live-admission.patch](five-live-admission.patch) to a clean checkout of firmware base `1c6f0ed943c96d90e46c70914e526866300aab67`.
2. Run [build-diagnostic.py](../build-diagnostic.py) using the archived [five-peer flags](../latest/exact-pool/five-flags.txt) and [build settings](five-settings.json). The native JieLi toolchain was 20260730.1 and the AC79 SDK was pinned to `5fa84a9b2f723a5e9337ad79dc2ad741fc98fe2d`. Both models linked with 584 bytes above the pool reserve.
3. Follow the [replay instructions](../README.md). The rebuilt emulator uses lab snapshot `ba83317aa55cbcdb2830c5da97d5f64b763499e2` plus the archived DMA and service-observer patches. If the original controller templates are unavailable, apply [public-controller-fixture.patch](public-controller-fixture.patch) in the handoff checkout and use the two [v0.0.26 release packages](https://github.com/gobbajogger/DnBOX/releases/tag/v0.0.26) as the pinned templates. The fixture checks the package hashes and verifies that both contain the exact archived controller payload. The restored baseline reproduced the archived timing and PCM hashes on both models.

## Experiment results

A passive instruction census reproduced the audio and DMA files and the final RAM and NOR byte for byte. Synth One led main-core audio work, and the 909 and its tom kernels led the peer count. Display rasterization and compression also accounted for substantial foreground work.

Both physical access endpoints were offline. The runs below use the full-tail diagnostic flag. Real-time playback and installable qualification remain pending.

| Profile | Duration (s) | Peak (ms) | Missed refills |
| --- | ---: | ---: | ---: |
| `bank-spans-elite-live` | 8 | 15.510 | 231 / 612 |
| `baseline-elite-live` | 8 | 16.095 | 242 / 612 |
| `baseline-pro-live` | 8 | 15.731 | 243 / 612 |
| `cadence-elite-live` | 8 | 15.330 | 232 / 612 |
| `center-kits-elite-live` | 8 | 15.515 | 231 / 612 |
| `d8-o3-elite-live` | 8 | 15.188 | 232 / 612 |
| `d9-o2-elite-live` | 8 | 15.715 | 232 / 612 |
| `drum-ima-elite-live` | 8 | 15.653 | 232 / 612 |
| `exact-five-elite-live` | 8 | 15.480 | 238 / 612 |
| `five-live-elite-24s` | 24 | 15.822 | 1611 / 1991 |
| `five-live-elite-held` | 8 | 14.189 | 295 / 612 |
| `five-live-elite-live` | 8 | 14.984 | 232 / 612 |
| `five-live-pro-held` | 8 | 14.161 | 293 / 612 |
| `five-live-pro-live` | 8 | 14.984 | 232 / 612 |
| `five-reverb-elite-live` | 8 | 15.072 | 230 / 612 |
| `five-reverb-pro-live` | 8 | 15.576 | 233 / 612 |
| `fx-control-elite-live` | 8 | 15.569 | 231 / 612 |
| `hot-lookup-elite-live` | 8 | 15.408 | 231 / 612 |
| `live-chicago-elite-live` | 8 | 15.169 | 232 / 612 |
| `plan-2-elite-live` | 8 | 17.783 | 263 / 612 |
| `plan-20-elite-live` | 8 | 15.146 | 229 / 612 |
| `plan-4-elite-live` | 8 | 15.654 | 229 / 612 |
| `raster-packet-elite-live` | 8 | 15.487 | 232 / 612 |
| `s1-o3-elite-live` | 8 | 15.444 | 231 / 612 |
| `selective-sram-elite-live` | 8 | 16.329 | 237 / 611 |
| `upper-elite-live` | 8 | 16.212 | 238 / 612 |
| `upper-live-elite-live` | 8 | 15.100 | 234 / 612 |
| `voice-spans-elite-live` | 8 | 15.607 | 232 / 612 |
