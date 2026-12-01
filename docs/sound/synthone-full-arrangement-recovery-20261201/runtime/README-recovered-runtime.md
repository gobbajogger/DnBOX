# Recovered native runtime and public baseline — 2026-12-01

The runtime dependencies and two pristine public baseline builds are ready. No firmware guest or timing qualification has run in this recovered environment. The authoritative compact receipt is `runtime-recovery.json`; individual build and verification receipts retain full commands, source identities and output hashes.

## Source and recipe

The clean build worktree is `/workspace/scratch/108720a099e0/native-baseline-source` at commit `a75116c5f96cbd975feb18aff89a18f3b29e4041`, tree `dc8388a592d09fcdce6bf1c336e2d2649413d87a`, firmware subtree `40284b4343317e8aa67b26048c73b10f762b1ff3`.

Both models use the committed production flag file, SHA-256 `033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc`, and unchanged `direct-settings.json`, SHA-256 `1f33f5a4a7ce5a691b11c0c61b308d54c2baf4bcf958ee6321209f9e7001f02f`. The existing native wrapper stamps the actual source commit and uses version label `0.0.31`. This is a local baseline build, not publication.

The executed commands were:

```sh
python3 -B /workspace/scratch/108720a099e0/recovery-runtime/build_baseline.py elite
python3 -B /workspace/scratch/108720a099e0/recovery-runtime/build_baseline.py pro
```

The driver refuses to overwrite existing profiles or receipts. Each model receipt retains the full build invocation, environment, every subprocess command, application link map, exact input hashes, output hashes, and independent decoder layout audit. No firmware sources were edited.

| Model | Native profile | App bytes | XIP free | Ordinary RAM free | Permanent code | Leased code | Pool margin | Audited transfers |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Elite | `build/recovery-baseline-elite/smk37-elite` | 552,308 | 364 | 724 | 40,376 | 95,416 | 688 | 7,038 |
| Pro | `build/recovery-baseline-pro/smk37` | 552,300 | 372 | 724 | 40,376 | 95,416 | 688 | 7,038 |

Both `audit-layout.py --direct` runs passed. The audit verifies the complete 158,400-byte global delay ring, physical DMA banks, no software audio bank, stack/pool boundaries and copied-code relative transfers using both the native objdump and emulator decoder.

**Composition requirement:** the fresh `app-tail.bin` is **1,295 bytes** for this public source, SHA-256 `1c1e81a0bef8d74e54178680961bc987e08f95fbcedfd81d5c55fcc7b45d36a9`. Use the entire current native application and this tail with the verified original controller. Do not substitute the historical 1,266-byte tail. The `.fwsc` outputs here are native unbundled packages; staging must still perform and verify the controller composition.

## Recovered dependencies

Source `native-env.sh` to expose the recovered JieLi toolchain, full AC79 SDK and exact packaged sample inputs. This only selects inputs; it starts no build or guest.

The compiler matches SHA-256 `c45189ee624de0430deb0db02e6dce171fb5538e7fe323e3964dc8ac6236240f`. The full SDK archive matches `929ec0b652c1e246aa066c5ff4bc6068e1fd145501adce30187b8497b93276b6` and all three packaging inputs match their build pins. The surviving toolchain ZIP has a different container hash from the historical README, but all 599 member file hashes, 44 symlink targets and 52 directory types match the owner private-kit member manifest. Mode differences are recorded separately; no file/type/target mismatch was found.

`nightly-payloads/` contains the exact 906-program pack, two five-BREAK slots, controller and both published OTA loaders. They were extracted independently from hash-pinned published Elite and Pro packages and compared. `default_breaks.py` also rebuilt both slots byte-for-byte from the committed source. `payload-recovery.json`, `five-breaks-rebuild.json`, and `native-inputs-receipt.json` contain the complete hashes.

## Emulator

Public base commit: `d4afcda318d3e66decfc51bf6e24b2272f6bc86b`. The two existing documented DMA-witness patches are applied exactly; the resulting six-file diff is retained as `emulator-applied-source.patch`. Rust 1.95.0, the unchanged lockfile, tool paths and dependency environment are pinned in the receipts.

| Executable | Path under recovery-runtime | SHA-256 |
|---|---|---|
| Replay | `public-build/release/fm1-live` | `cc5d6787ecded77cf8551643c056a3b09da550c97e648939d7c39981292c7ed9` |
| Decoder | `public-build/release/fm1-emu` | `b7b8f392794537764ad421d3149d2ad2b7ca7220af2cb5d4666a0f98dce887cd` |

The strict source clock is eight emulator ticks per CPU cycle. The 10 DMA witness tests, one timer/audio clock test and two live rejection tests all passed. The live tests reject profiler and instruction-trace overrides before loading any package. No firmware guest was launched.

Source `emulator-env.sh` for local Rust/build dependencies. It selects no firmware, clock override or execution mode. These freshly built binary hashes differ from the historical executables; no old timing result or binary identity is transferred to them.

## Remaining qualification

The coordinator owns fixture recovery and all 150 authored target checks for the hard scenes. Fresh controller-composed packages, layout-derived offsets, project/seed/USB identity, runtime clock/load/voice checks and strict DMA replays remain to be performed after that fixture review. The old H29 hard-scene captures and 91-row ledger were not recovered by this dependency restore.
