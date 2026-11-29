---
artifact_contract: "ce-handoff/v1"
title: "Synth One full-arrangement real-time handoff"
created_at: "2026-11-29"
repository: "gobbajogger/DnBOX"
branch: "lane/sound-realtime-handoff-2026-11-29"
head: "1c6f0ed943c96d90e46c70914e526866300aab67"
resume_focus: "Reach zero missed refills with the stock full arrangement"
keywords: ["Synth One", "SMK-37", "DMA", "real-time", "handoff"]
---

# Synth One full-arrangement real-time handoff

The user wants sustained zero-dropout playback on stock Elite and Pro with six Synth One voices, live Delay and Room, Chicago, 11 triggered rows in each drum kit, all authored tails and BREAK. The replay runs at 360 MHz and 44.1 kHz stereo with 512-frame DMA halves. The physical period is 11.605 ms and the engineering target is 10.809 ms plus zero failed refills. This remains pending. All results are strict emulator diagnostics. Both device endpoints were offline at handoff.

## Where to start

The subsequent [guarded DSP experiments](guarded-dsp/README.md) contain complete source patches, both board receipts, and the same-executable flash control. Start there for the latest full-arrangement measurements.

- [Source commit](evidence/source-commit.txt) identifies the exact fastest held diagnostic sources. Its parent `7892b3aa083a49011c0b69c97e1029f4338addc1` is the base for the [alternative source patches](variants/). Apply an alternative to that parent in a separate worktree. The branch descends from public integration commit `73749f55d17a0643f1ddd072114172d29eecc2ae`.
- [51 independently re-scored replays](evidence/phase-zero-summary.txt) verify the full workload and 614 refill edges per run. All fail the timing gate. The saved source measures 14.915/14.919 ms with 307 misses each held, 169/184 misses on the original arp tape, and 16.686/16.665 ms with 252/252 misses on the sustained live chord. The alternative compact build reaches the fastest Elite live peak, 16.414 ms with 253 misses.
- [Phase-zero replay configuration and model receipts](evidence/) pin the project, events, model-specific controller, seed, ELF, output and DMA hashes. The original panel tape and the supplemental sustained live six-note arp are separate test scenes. The live replay sends the added notes after transport starts. A capture of the source tree is not a reproduction of the binary hashes without the matching toolchain and fixtures.
- The saved held build combines guarded prepared voice code, a bounded full-rate low-cut ladder, exact stereo compression, exact LFO copies and 808 comparison simplifications. The 695-program host comparison for the isolated low-cut change altered only program 518 and measured at most 0.02337 dB level and 0.23103 dB spectral RMS change. The exact compressor matched 9,298,405 stereo frames and complete DSP state through seven worker failure modes. The fastest held build has only 4/12 B application flash free.
- The combined quarter-waveform diagnostic fits both boards with 1,812/1,820 B of flash free. It still misses 304 held refills per board and 250/248 live. The isolated quarter path saves about 0.88 core-ms and retains a measured transition waveform step. Its source is preserved for reference. Sustained live observed work still reaches 24.037 core-ms after subtracting traced waits, TIMER5 and modeled flash stalls. Two cores provide 23.210 core-ms per physical half. Earlier scheduling, cache placement, and hardware EQ studies offered insufficient savings.

## Reproduction inputs

[Fixture sources](fixture/) include the project serializer, target layout probes, pinned-input checks, original and live replay scripts, a raw DMA scorer, and the DMA observer patch. The [panel tape](direct-dma-startup/heavy.keys) is the unchanged 922-event input. The witness patch applies to the lab emulator snapshot `ba83317aa55cbcdb2830c5da97d5f64b763499e2` and reproduces the changes in `b36fb1c04c6ae5829500b4d2b12c27540172ad8f`. The tested witness executable SHA-256 starts `fe51223ea2d451e3`.

Exact replay also needs the approved JieLi PI32 toolchain, AC79 SDK, the lab emulator base, and the matching controller templates. The templates must be obtained from their authorized source with the hashes enforced by `fixture/stage.py`, then placed as `pinned-elite.fwsc` and `pinned-pro.fwsc` alongside this README. Firmware binaries, controller bytes, SDK inputs, raw captures and seeds are outside this handoff. The old executor stored them under `/workspace/scratch/dnbox-native-sdk` and the emulator under `/workspace/scratch/dnbox-heavy-dma-witness`. Those are machine-local paths.

Use the pinned model's `flags.txt` as `DN_EXTRA`, `DN_START=2`, `DN_TILE=256` and `DN_EXTRA_OZ` from `fixture/cold-units.txt`. Set `DN_SOURCE`, `DN_OUTPUT`, `JIELI_TOOLCHAIN` and `AC79_SDK`, then run `bash fixture/build-diagnostic.sh MODEL full-tails`. The quarter variant additionally puts `dsp/drum808.c` in `tools.build.OZ_UNITS` for its measured diagnostic. Rebuild the fixture serializer with `build-project-builder.sh` and compile both C layout probes for the exact target flags. The measured layout used `X0X_S1C=1`, `X0X_SYNTHONE_PATCH=1`, `DNBOX_DIAG_STEADY_VOICE=1`, `DNBOX_DIAG_COMP_DB_BOUND=1` and `DNBOX_DIAG_LOWCUT_KERNEL=1` for the saved source. Compile the supplemental live layout as `fixture/live-arp-layout.bin`. Stage the full project and use the matched ELF and `--dma-witness --offsets 0 --diagnostic-full-tail`. Full-tail diagnostic builds deliberately fix the nominal tail cutoff. Production tests must also verify the normal guard retains it.

The next meaningful checkpoint is a measured reduction in sustained DSP service under the unchanged workload. Recheck current project authority before any device action or integration. The phase, role, gesture and physical qualification matrix remains open. Installable packaging is gated on a qualifying zero-refill build.
