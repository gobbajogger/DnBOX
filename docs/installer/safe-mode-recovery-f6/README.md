# SAFE MODE recovery using the complete 0.0.28 application

These local candidates use the exact complete 0.0.28 packages from application
source `f6ecccfc94d31d619ef95c6207f66472d46d3679`. Only `ota.bin`, its required
descriptor fields, subsequent aligned file offsets, and enclosing package
length/checksums change. Application, controller, XDATA, both Synth One bank
extents, and both bundled BREAK images remain byte-for-byte equal to that
baseline. The earlier d42-based candidates and their evidence are historical.

The dedicated SAFE MODE installer must preserve existing samples and must not
upload the bundled BREAK entries. Keeping those entries in the package preserves
the complete build's content; their presence does not authorize writing samples
during recovery.

## Exact candidate packages

| Model | Bytes | Package SHA-256 |
|---|---:|---|
| Elite | 857761 | `baaec3c668422a998e6659eda09e3229fe3732f5b790a0b4b6a6ad51223c4346` |
| Pro | 857761 | `9a3f30074765849e74ff928c0ca5b83ec5ade02ef1420837c199ae5d1886be10` |

The baseline package hashes are respectively
`251b0f7f03034aedb215770094d97c95572825a9807e0dc914d9f99354205b96`
and `fa06ab6e227d2dfadeaa83c777f31d41cded81ed3d05843f538d69acd2d4431f`,
each 857505 bytes. `elite-package.json` and `pro-package.json` contain the exact
payload hashes, preserved-content assertions, native build provenance, and
qualification-result hashes.

Both packages contain seven types: `0, 100, 101, 104, 105, 106, 107`. They have no
separate type-102 FITTAB entry. Their 4 KiB FITTAB image is SFC-encrypted inside
`flash.bin` at flash offset `0x9BE00`; FTR1 starts at `0x9C380`. After the expected
decryption, its FTR1 payload is 2485 bytes with CRC/build identity `bcb5512e`.
The compiled application reads that embedded location. The `compiled-app/`
evidence independently checks the exact package's native instruction constants.

## Reproduce

Use this source checkout after building the dedicated native loaders with the
adjacent `build-loaders.py`; preserve the matching `native-build.json`. The
repack script validates every native source hash, profile flag, loader body,
OTA wrapper, baseline hash, and every unchanged payload before writing output.

```sh
node docs/installer/safe-mode-recovery-f6/make-fixtures.mjs /tmp/recovery-samples

python3 -B docs/installer/safe-mode-recovery-f6/repack-loader.py \
  /path/to/original-complete-Elite.fwsc \
  build/safe-mode-recovery-loader/elite/ota.bin \
  build/safe-mode-recovery-loader/elite/loader.bin \
  --model elite \
  --build-record docs/installer/safe-mode-recovery-f6/native-build.json \
  --out /tmp/DnBOX-0.0.28.1-SMK37-Elite-recovery.fwsc \
  --receipt /tmp/elite-package.json

python3 -B docs/installer/safe-mode-recovery-f6/check-candidate.py \
  --model elite \
  --baseline /path/to/original-complete-Elite.fwsc \
  --candidate /tmp/DnBOX-0.0.28.1-SMK37-Elite-recovery.fwsc \
  --receipt /tmp/elite-package.json \
  --previous /path/to/original-d42-0.0.28-Elite.fwsc \
  --samples /tmp/recovery-samples \
  --output /tmp/elite-checks
```

Repeat with `pro`, the matching Pro packages, and the Pro native loader outputs.
The scripts also accept `DNBOX_RECOVERY_SOURCE=/absolute/source/checkout` when
run from an external evidence directory. They have no device or publication
path and never replace the baseline packages.

## Verified scope

The original `tests/ota_test.c` replays the application stage against each exact
candidate. Its OTA inputs are verified identical at the d42 and f6 source pins.
Both models complete in 22 requests, preserve everything outside staging
`[0xBB000,0xC0000)`, and stage the exact loader bytes with valid records. Existing
disconnect, acknowledgement, and boot-cleanup checks also pass.

The stage-two replay uses the production portable loader with
`DNBOX_INSTALL_S1_906=1` and `DNBOX_SAFE_MODE_RECOVERY=1`. For each model it starts
with either the original d42 application and erased/corrupt external FITTAB, or
the f6 application and erased/corrupt embedded FITTAB. All four cases per model
complete in **1780 requests** and satisfy the application's actual FTR1
predicate after expected SFC decryption. This lower count is verified by native
replay: omitting the separate FITTAB entry removes 24 requests.

Every case verifies the exact final application/controller, XDATA, and bank
extents; all three existing sample capacities; recovery shadows; project/store
regions; flash head; calibration and protected ranges; and the now-unused
external FITTAB sector. It preserves 57 valid-looking update-record patterns
embedded across user-data sectors, retires the real update record at `0xBFF00`,
and asserts every changed byte, erased sector, and programmed page lies within
the allowed write ranges. The synthetic samples deliberately differ from the
bundled BREAKs and remain unchanged.

Before each success case, oversized headers in each of the two active slots and
two restorable recovery shadows return **−20 after 19 requests**. Each refusal
must preserve all 1 MiB of NOR byte-for-byte and perform no erase, program,
record clear, or final acknowledgement. The sample guard is reached eight
requests earlier because the separate FITTAB preflight is absent.

The logs record all overwritten ranges. Starting from d42 requires 31 sector
erases; starting from f6 with an erased embedded table requires 26, and with one
corrupt table byte requires 25. In these fixtures the real record sector is
erased without reprogramming. No write touches existing sample or store bytes.

ASan and UBSan run with fatal findings; leak detection is disabled for this
ptrace-host environment. These are native host replays of the actual package
and loader code. They assume the expected chip key and `flash_ok`, do not run
the complete application or hardware SFC controller, and do not establish a
physical keyboard boot or recovery. Public UI, transport, and owner-device
confirmation remain separate checks.
