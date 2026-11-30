# Final public candidate native and strict-emulator validation

**PASS:** both native models, exact application-plus-tail composition, and both finite strict-DMA replays.

Source commit: `67688064b1dbc02b4ee5652b57cac03038019ede`.  
Source tree: `0b795fad516e0611cc09c89fa44c8e3e14b653a4`.

## Native fit

| Measurement | Elite | Pro |
|---|---:|---:|
| Application bytes | 552,644 | 552,636 |
| XIP free | 28 B | 36 B |
| Ordinary RAM used / capacity | 99,092 / 99,840 B | 99,092 / 99,840 B |
| Ordinary RAM free | 748 B | 748 B |
| Pool used / capacity | 123,984 / 132,864 B | 123,984 / 132,864 B |
| Pool margin above 8,192 B reserve | 688 B | 688 B |
| XDATA free | 114 B | 114 B |
| FITTAB free | 47 B | 47 B |
| Application tail used / capacity | 1,266 / 1,312 B | 1,266 / 1,312 B |

The retained native profile and memory limits were unchanged. The isolated source, materialized source closure and shared inputs remained unchanged before and after validation. Both applications contain the public commit stamp. Compiler/linker command traces and maps are retained.

The earlier public candidate `f52b50459626f3bf5e0c24dced773b858638b1ab` overflowed XIP by 96 B / 88 B. The scoped pad-value reuse optimization reduced the mapped code/load span by 128 B. A local exact-tree measurement passed before the final public stamped build; those separate run directories remain available.

## Exact composition

Both final packages preserve their freshly built application and 1,266-byte tail exactly. Protected flash equals the native application plus the pinned controller. The pinned published loader, XDATA, FITTAB, sample banks and all other non-application regions remain unchanged. The emulator stages replace only protected flash and XDATA in their pinned seed; project/sample/workload data is unchanged.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Elite app | 552,644 | `92e44bbef3642d6b6e67b96657ad7fb336923585e0ac2befe3c8b84eeaf6d4b0` |
| Elite ELF | 670,784 | `fbdeeca4d45b610c4651c676cc50d2a8bc58379f5580f3661b1ea1a49f913ef2` |
| Elite package | 857,761 | `99ab645ebcde404d87a13b9da6a003cb28fffdf4b10de60e5460f2d16c8f105d` |
| Pro app | 552,636 | `5dc2b2e313831555394c8b850486a9d12b4717292708bb5568aedcc9ae590b5c` |
| Pro ELF | 670,776 | `f315f2b8736125ba93caea887007b3ec8db56b403a68965b9de0906249441189` |
| Pro package | 857,761 | `4d159776aa049f40696ceb0bafd7bc581fc0e79269248865b87648d53477bc30` |

App, ELF, package, PCM, RAM/NOR/seed and other generated build artifacts remain in this local run. No binary was published.

## Finite strict-DMA replay

Each model ran the unchanged loaded six-note Synth One / Chicago / both kits / BREAK fixture at 360 MHz for 24,000 simulated ms with strict and no-skip modes enabled. Each process had a finite 900-second wall deadline. Current-capture scoring checked complete refill writes, active-bank preservation, physical DMA cadence and requested shot coverage.

| Measurement | Elite | Pro |
|---|---:|---:|
| Peak audio render | 9,832 µs | 9,833 µs |
| Minimum refill margin | 1,779.782 µs | 1,778.621 µs |
| Scored DMA refills | 2,005 | 2,005 |
| Firmware late events | 0 | 0 |
| Audio xruns | 0 | 0 |
| Guard activations | 0 | 0 |
| UI frame starts | 691 | 694 |
| Incomplete / late / active-bank-modified refills | 0 / 0 / 0 | 0 / 0 / 0 |
| Loaded nonzero banks after 6 s | 1,550 / 1,550 | 1,550 / 1,550 |
| Kit rows triggered | 11 + 11 | 11 + 11 |
| Font validity | Pass | Pass |

All scored refills were valid; peak render remained below the unchanged 10,809 µs limit. Both runs ended normally, and source/native/package/input identities were checked again after capture.

## Receipts and scope

`evidence-files.json` provides exact absolute paths, original sizes and SHA-256 hashes grouped into receipts, text logs, compressible maps/command/DMA traces, screenshots, reproduction files and local-artifact hashes. No copying or compression was performed by this validation worker.

- `native-build.json`: `854c57d474a52ab9431e76ffbc57f752ed7afe7d8f2a8c85e3184877c78b3aa9`
- `package-manifest.json`: `a2fa49e377ea5a554bf34a74a7cb28bd4c5d9efc06522e257cadd0a44c20f65b`
- `emulator-results.json`: `3e63d6d7a69bbbde51c04413096c6fbbade0b0a7c5d9a6063610c3aa4c991273`

These results establish exact native fit, package-byte integrity and the two finite strict-model playback runs. They do not establish physical keyboard boot/latency, a full product gate, flashing, release publication or production promotion. No further optional tests or source edits were performed.
