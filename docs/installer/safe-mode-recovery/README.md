# Local candidate: SAFE MODE factory-data recovery

These are offline qualification results for two dedicated loader-only package
candidates. No device was accessed or written and no package was published by
this work. `local-candidate-verified` means the checks below passed; it is not a
physical boot result or an unrestricted installer admission.

## Exact final candidate identities

| Model | Package bytes | SHA-256 | CRC32 |
| --- | ---: | --- | --- |
| Elite | 751380 | `31e79d6c75cce179f41018767361d10066a0c5643ba48fada93489607b5663bc` | `5d9dc149` |
| Pro | 751380 | `bccb89e62d7ec532186188628f30801aea97d9d8e1ea2f58f14fe284c3ef2549` | `3728bf4f` |

The files are local scratch products named
`DnBOX-0.0.28-SMK37-elite-safe-mode-recovery.fwsc` and
`DnBOX-0.0.28-SMK37-pro-safe-mode-recovery.fwsc`. Reproduce them with the commands
below; the package receipts contain every payload's hash, size, offset and CRC16.
The application still identifies as 0.0.28. Only the RAM update loader is new.

| Model | Wrapped OTA bytes | OTA SHA-256 |
| --- | ---: | --- |
| Elite | 8724 | `800c5ea56487f85c047466ed4e3970b2d070c4f73551582c926e3de82622d4fa` |
| Pro | 8718 | `67ffe2a63fc555e0462f0e0ab783f510cecb7a64fa870a4d3a1a007644a6b9b4` |

`native-build.json` pins the native source hashes, compiler defines, RAM bounds
and per-model binary hashes. Its required profile defines include
`DNBOX_INSTALL_S1_906=1` and `DNBOX_SAFE_MODE_RECOVERY=1`. The latter restricts the
final update-record scan to the application's existing OTA staging window
`0xBB000..0xBFFFF`. It does not change the general loader profile.

The `preliminary-*-package.json` receipts are historical **general-profile**
dry-run results from before the dedicated profile and terminal-result reporting.
They are not the final candidates and have no recovery qualification claim.

## Package construction

The immutable original Elite/Pro 0.0.28 files are the baseline, from source
`d42b93372037b3e7735ce94f38ac7d5494b563ac`. Their SHA-256 pins are enforced by
`repack-loader.py`; they are not overwritten.

The script extracts the six existing files and invokes the existing
`tools/fm1pkg_make.py:ufw` function with their exact bytes. Repacking with the old
OTA must first reproduce the entire old `.fwsc` byte for byte. It then replaces
only `ota.bin` with the model-specific native build. The new wrapper must equal
`tools/build.py:ldr_wrap(native_loader)` and match the native build record's hash.

The packer recalculates the OTA payload CRC16, the encrypted file-table CRC16,
the header CRC16 and the total length. Non-OTA descriptors retain every field
except an offset when alignment requires relocation. The existing application,
controller, flash head, slot map, XDATA, FITTAB and both bank extents retain every
payload byte. Their internal CRCs consequently remain unchanged.

The final OTA grew beyond its old 8704-byte aligned slot. Therefore optional
extents move forward by 256 bytes and the raw package grows by 256 bytes. This is
a container-layout adjustment, not a firmware-data change:

| File | New logical offset | Bytes |
| --- | ---: | ---: |
| `flash.bin` | `0x400` | 643072 |
| `ota.bin` | `0x9D400` | 8724 Elite / 8718 Pro |
| `xdata.bin` | `0x9F700` | 8192 |
| `fittab.bin` | `0xA1700` | 4096 |
| `s1-head.bin` | `0xA2700` | 69632 |
| `s1-tail.bin` | `0xB3700` | 16384 |

Strict `package_nightly.inspect` admission checks the resulting model, version,
all outer/nested CRCs, controller pin and split-bank structure before the file is
written. The existing atomic `add_ctl.write_package` path performs a readback.
The controller remains 61552 bytes with SHA-256
`a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984`.

Do not use `tools/fm1pkg_make.py`'s ordinary CLI to rebuild `flash.bin` for this
operation: its application/SDK reconstruction is unnecessary and its CLI does
not expose the split-bank argument. Do not use the older
`tools/check_native_build_output.py` as this candidate's admission check: its
allow-list supports at most five entries and does not include types 104/105.
The current strict package and split-bank validators are used instead.

## Factory-data finding

The SAFE MODE label `FACTORY DATA: REINSTALL` is assigned by
`firmware/src/app/main_fm1.c` when the hardware flash check fails or
`fittab_rodata_valid` rejects the required FITTAB constant block. This occurs
before the split Synth One bank is initialized. It does not specifically mean
that the 906-preset bank is invalid.

Both original packages' complete FITTAB sector equals
`build.fittab_image(build.fittab_rodata())` from the unchanged application source.
The `FTR1` block at sector offset `0x580` has length **2485**, CRC32
**`bcb5512e`**, and that same build/content identity. The package is internally
consistent and matches the source that generates the application's expectation.
The repack script preserves this entire sector unchanged.

`check-candidate.py` verifies these application inputs still match the pinned
application source. After the real loader replay, it invokes the actual
`firmware/src/app/fittab.h:fittab_rodata_valid` function on the installed NOR
bytes with that source-derived expected length and identity. An initially erased
sector and an initially corrupted FTR1 block both change from rejection to
acceptance. This establishes that the candidate installs the bytes required by
that specific check, with `flash_ok` assumed true. It does not establish the
physical flash ID/read behavior or execute the entire application startup.

### Compiled application FTR1 check: PASS

An independent binary check closes the link between those source-derived
expectations and the actual applications in both final candidate packages.
The package application areas were decrypted with the existing `add_ctl._open`
implementation. The code bytes at offset `0x120` in the decrypted area, length
`0x86EE0`, are
byte-for-byte identical to the corresponding original 0.0.28 application.
Those exact bytes were wrapped as an ELF32-pi32v2 section at `0x02000120`, using
the native loader ELF's machine and flags, and disassembled with the recovered
JieLi `objdump`.

Both binaries have the following argument setup at `0x02057200`, followed by the
validator call at `0x0205721C` and the failure branch that sets safe-mode reason 2:

| Compiled argument | Value |
| --- | --- |
| FTR1 XIP pointer | `0x020FA580`, corresponding to flash `0xFE580` (FITTAB + `0x580`) |
| Available bytes | `0xA80` / 2688 |
| Magic | `0x31525446` / `FTR1` |
| Payload length | `0x9B5` / 2485 |
| CRC/content identity | `0xBCB5512E` |

The FTR1 magic, length, CRC and identity in each exact candidate equal these
compiled values, and the packaged payload's independently calculated CRC32 is
also `0xBCB5512E`. This verifies the compiled expectation, not only the source
generator. It does not measure the keyboard's current FITTAB bytes or flash ID.

| Model | Decrypted application code SHA-256 |
| --- | --- |
| Elite | `f0cd1818184c419bb8e0e02b42f9ca6965397c0f65fa2daac6011a4101c46817` |
| Pro | `105a44ddd40538ad166f7a920e468757fd987bb0a6e7a23d21b2bfd2ae6cca1e` |

The package and application hashes, assertions and native disassembly excerpts
are retained in [compiled-app/compiled-ftr1.json](compiled-app/compiled-ftr1.json),
[the Elite call excerpt](compiled-app/elite-ftr1-call.txt) and
[the Pro call excerpt](compiled-app/pro-ftr1-call.txt). No device was accessed.

## Executed qualification

Both Elite and Pro passed under AddressSanitizer and UndefinedBehaviorSanitizer
with fatal sanitizer findings enabled. LeakSanitizer alone is disabled because
this host uses ptrace. No compiler or runtime stderr was accepted.

### Stage one: actual shipped application OTA code

The runner materializes `tests/ota_test.c`, `firmware/src/ota.c` and its endian
header directly from pinned application commit `d42b9337`, so later loader work
cannot silently replace the stage-one implementation under test.

For each final package, the model-specific identity, loader wrapper/header,
staged contents, update-record CRC, model-specific parameter identity and
staging boundary pass. Stage one uses **22 requests** and writes only within
`[0xBB000,0xC0000)`. Existing interruption and missing-final-confirmation cases
also pass. These are the actual package bytes, not synthetic loader bytes.

### Stage two: installed bytes and preservation

For each model the real portable C loader runs four cases: an existing identical
0.0.28 application or an older 0.0.26 application, each with erased or corrupted
installed FTR1 data. Every case finishes after **1804 requests**. Every installed
app/controller/XDATA/FITTAB/bank byte matches the candidate.

The fixture contains three valid synthetic sample images. It injects **57
CRC-valid update-record patterns outside the OTA staging area** across project,
boot-screen, owner, recovery-shadow and all three sample regions, then updates
the synthetic samples' data CRCs. Every byte of those regions remains identical
after the update. The actual staged record at `0xBFF00` is retired. The flash
head, BTIF/USRTRIM, retained user resources and key_mac also remain identical.

Every erase and program call is recorded by the host adapter. Every changed NOR
byte is checked against an explicit expected write-range set. With the identical
0.0.28 app already installed, the observed ranges are:

| Operation | Observed ranges, end exclusive |
| --- | --- |
| Erase, 25 sectors | `[0xAD000,0xAF000)`, `[0xBF000,0xC0000)`, `[0xD2000,0xD6000)`, `[0xE3000,0xF4000)`, `[0xFE000,0xFF000)` |
| Program | `[0xAD000,0xAF000)`, `[0xD2000,0xD6000)`, `[0xE3000,0xF4000)`, `[0xFE000,0xFF000)` |

For the 0.0.26 initial app, both erase and program also cover
`[0x4000,0x8B000)` and `[0x9C000,0x9D000)`, for 161 total sector erases. The
already-identical controller sector range is skipped. The complete per-case
traces and source hashes are in `{elite,pro}-checks/`.

The existing `tests/host/s1_split_package_test.py` also passes with both final
packages: complete authenticated bank, sample map, corrupted-bank refusal and
refusal of its ordinary no-backup loader-mode path. See `split-package-tests.log`.
No ordinary installer guard is relaxed by these evidence scripts.

## Reproduce

From the firmware repository root, after building the dedicated loaders using
`build-loaders.py` and its documented toolchain inputs:

```sh
node docs/installer/safe-mode-recovery/make-fixtures.mjs /tmp/dnbox-recovery-samples

python3 -B docs/installer/safe-mode-recovery/repack-loader.py \
  ORIGINAL-PRO-0.0.28.fwsc \
  build/safe-mode-recovery-loader/pro/ota.bin \
  build/safe-mode-recovery-loader/pro/loader.bin \
  --model pro --build-record docs/installer/safe-mode-recovery/native-build.json \
  --out /tmp/DnBOX-0.0.28-SMK37-pro-safe-mode-recovery.fwsc \
  --receipt /tmp/pro-package.json

python3 -B docs/installer/safe-mode-recovery/check-candidate.py \
  --model pro --baseline ORIGINAL-PRO-0.0.28.fwsc --previous ORIGINAL-PRO-0.0.26.fwsc \
  --candidate /tmp/DnBOX-0.0.28-SMK37-pro-safe-mode-recovery.fwsc \
  --receipt /tmp/pro-package.json --samples /tmp/dnbox-recovery-samples \
  --output /tmp/pro-recovery-checks
```

Repeat with the Elite files and `--model elite`. Paths are inputs; package and
source hashes are the identities. A loader, source or profile change requires
a fresh native build record, repack receipt and replay. Source changes during a
replay fail the check.

## Remaining limits

This evidence does not identify the user's actual failing flash header or prove
that the keyboard has recovered. A hardware `flash_ok` failure can still produce
the same startup message and is outside the host simulation. Native source and
compiled-loader checks complement, but do not replace, physical-device results.

A new bundled `ota.bin` is staged only by a running application's stage-one OTA
path. It does not replace an old loader already executing stage two. Any dedicated
SAFE MODE entry flow must distinguish those states and retain model, package,
sample-capacity, profile and terminal-result checks. Publication and physical
recovery remain separate from this local qualification.
