# DnBOX nightly TEST build — 30 November 2026

This records the reviewed consolidation for [PR #1023](https://github.com/gobbajogger/DnBOX/pull/1023). It is a **0.0.31 TEST build for Elite and Pro**, with focused native, package, emulator and host evidence. It does not declare the full product roadmap or historical full gate complete.

## Source and branch decisions

The binary source is **`8c92eaa1ea45924d7f121b9de7d7db2be8247b0f`**, tree **`45e6321b7e99c43173737cabb97be6b2b861be08`**. This evidence/test commit adds no firmware or build-input changes after that pin.

The [79-branch inventory](firmware-branch-audit.md) records every original tip and disposition. Twenty-two tips were already in the current build lane. Included work is:

- [#1022](https://github.com/gobbajogger/DnBOX/pull/1022): Synth One selected/idle CPU reduction, `bd3bbdac2ccf60f1c9236a0419ff03baf2b83dc8`.
- [#1021](https://github.com/gobbajogger/DnBOX/pull/1021): direct Synth One controls, `f4402108ffe1539a18edddfb90c1cbfece2b1499`.
- [#1020](https://github.com/gobbajogger/DnBOX/pull/1020): playback screen raster caching, `28cbf5c0187822d264450a62d7ff7d9e5b89663c`.
- Isolated `a7efecf60ccd2feea708ee90a012066d16a9beff`: compact SMC feedback cache. Its unrelated older lab ancestry is not included.

The first three are parents of public integration `e747e874cffb3c0fd96d5a06f3e719d0243768e6`; its tree equals locally reviewed `8de950cef9358805f79a0e0811f947d8e2b99512`. The SMC successor `8c92eaa1` equals local `1607559766002e9f31d66377dd858c5f75dbc563`. Only the two test-runner registration conflicts needed manual union during the original merge. No production file was deleted.

Failed, superseded and unfinished experiments remain in their branches. See the [48-branch sound review](sound-branch-audit.md) and [isolated SMC review](review/smc-feedback-review.md). Firmware `main` is outside this TEST publication.

## Installable package identity

| Model | Bytes | SHA-256 | CRC32 |
|---|---:|---|---|
| Elite | 857,761 | `78618c1b42f97f42502b95a1a02399cc8ef96dc57c1ff12343e64b01cc59dc1b` | `03f89b1f` |
| Pro | 857,761 | `1b70304dc4e1abc8dc99a91dc0c5dfb9c10ba7a4e0050cc9b1631109ec8c57d3` | `2126956b` |

The selected package replaces the existing 0.0.31 TEST row; the stable/default choice remains unchanged. The publication target is the [nightly installer](https://gobbajogger.github.io/DnBOX-nightly/install/), with content-addressed packages under `artifacts/nightly-dev/<sha256>/`. Publication and live-byte verification are separate steps recorded by the site repository.

The [actual composer](native/reproduction/compose_candidate.py) keeps the **new application plus its new 1,266-byte editor tail** and restores the pinned published loader, controller, preset banks, samples and other non-application regions. Do not substitute the older display-only composer, which intentionally preserves an older tail. [Independent parsing and final evidence review](independent/package-review-final.json) verified all nested package checksums, native ELF/application equality, tail, controller ABI, fonts, FITTAB and preserved regions. [Independent recovery replays](independent/recovery-replay-final.json) checked both model identities and interrupted-install cases.

## Verified native results

| Measurement | Elite | Pro |
|---|---:|---:|
| Application size | 552,120 B | 552,112 B |
| Free XIP | 552 B | 560 B |
| Free ordinary RAM | 748 B | 748 B |
| Pool margin above 8,192 B reserve | 688 B | 688 B |
| Application tail | 1,266 / 1,312 B | 1,266 / 1,312 B |
| Peak render in loaded emulator scene | 9,859 µs | 9,842 µs |
| Valid scored DMA refills | 2,005 / 2,005 | 2,005 / 2,005 |
| Late/incomplete/active-bank violations | 0 | 0 |

Both 24-second strict-emulator runs used 360 MHz with direct DMA, six Synth One notes with Delay/Room, Chicago, all 22 drum rows, BREAK, and mixer delay. Both had zero firmware late blocks, xruns or load guards, valid fonts, and nonzero completed audio banks. This is a finite scene test, not every preset or a physical hardware measurement.

All **35 scoped package/check commands passed**. They include exact model identity, OTA staging, font repair/reinstall, 21 interrupted-sector and two final-handshake recoveries per model, 45 shadow-admission cases per model, XDATA/FITTAB and malformed-package checks, split presets, and idle-call relocation. The preserved safe-mode OTA loaders rebuilt byte-identically. [Result receipt](native/result.json), [command results](native/package-checks.json), [native maps and sizes](native/native-build.json), and [emulator results](native/emulator-results.json) retain the exact inputs and outputs.

The [native SMC map comparison](native/smc-native-layout.json) confirms 800 → 588 bytes for the configured `smc_states`: **212 B ordinary RAM and 400 B application flash saved per model**, with the pool margin unchanged.

## Host and screen integration

Twenty-one selected existing host registrations returned success after materializing the omitted original-synth/wobble reference trees. The initial setup failures are retained in [focused.log](host/focused.log); the successful affected rerun is [rerun.log](host/rerun.log). The generic skipped SMK package block in that runner is covered separately by the exact native package checks above.

Additional checks include the 906-pack idle/wake matrix (907 entries including the default; 512 signed-zero/control-boundary cases), 1,896 bank/preset/factory-arp checks, 3,610 preset navigation checks, and bounded LCD transfer. The idle-on/off host engine trace matches byte-for-byte. Direct Synth One UI checks cover 91 sound controls and both owners.

The independent [combined screen regression](review/combined-source-review.md) covers all **31 banks × two parts × two themes**, comparing **1,488 full framebuffers and 392 live edits** under production tape/thin/DMA rendering flags. All cached frames match forced repaint, and a stale-hash negative control is detected. A final run after SMC inclusion also passes with the same frame digest: [result](host/ui-tape-final-result.json), [log](host/ui-tape-final.log), [source identity](host/ui-tape-final-source.json). Its portable test is registered as `ui-synthone-tape` in `tests/run_tests.sh`. Three representative 240×240 dark/light SOUND, oscillator and ARP frames were also inspected for readability and clipping.

## Explicit limits and retained failures

- No physical keyboard was flashed or tested. Native emulator/recovery evidence does not establish the physical cause of previously reported missing-font behavior.
- The full historical host/product gate is not claimed. `audio-stress` validates behavior but its host timing reports mark two of three profiles outside per-engine advisory limits; the [plain](host/audio-stress-plain.json), [peaking](host/audio-stress-peaking.json), and [chorus](host/audio-stress-chorus.json) reports retain those results.
- The older SMC port fixture requires `BLEC_TWO_PEER=1`; its intended two-peer run passes 2,677 checks. Baseline and candidate fail the unchanged one-peer invocation. The generic project/SMC fixtures stop at pre-existing reset expectations and are not counted as passes. See the scoped SMC review.
- No all-factory audio-parity or all-heavy-preset timing pass is asserted. Failed experimental profiles stay out of this TEST build.

## Reproduction

Use [the final reproduction notes](native/reproduction/README-reproduction.md), pinned compiler/SDK identities, direct-profile flags, actual composer and emulator invocation. Private SDK/input payload bytes are excluded. The canonical result SHA-256 is `3a449547245548b5697fd31f5885dabdfae28b63ca1aa1c322cd2cb4095d649a`; [the curated manifest](native/evidence-sha256.json) hashes its preserved evidence. No legacy `DEV CHECKED` receipt was fabricated for a different build profile.
