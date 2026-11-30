# Request-27 installer repair candidate

Date: 2026-11-30. Baseline: firmware `d42b93372037b3e7735ce94f38ac7d5494b563ac`,
the source of the published 0.0.28 packages. This is a corrected RAM update-loader
candidate, not a deployed package or proof that the user's keyboard recovered.

## Reproduced defect and correction

The published split-bank loader serves two header reads, one app-key probe,
sixteen XDATA reads and eight FITTAB reads, then validates two active sample
headers and two recovery-shadow headers from local flash. Unsupported non-FF
shadow contents make that loader return `-20` after exactly 27 requests, even
when active samples fit. Its platform loop does not send the failure to the
browser, which remains at `write 27` until timeout.

The application never restores those unsupported shadows: `ed_smp_backup_present`
recognizes only FSMP magic, 16-bit version 1 and zone count 1..16. The candidate
uses that same recognition rule for the two recovery-shadow locations. Every
recognized shadow still passes the existing length/capacity check. Active sample
validation and failed-read rejection retain their original behavior.

The new classification does not erase or repair a shadow. Successful installation
preserves ordinary shadow sectors. Existing cleanup still retires a sector that
contains a recognized CRC-valid OTA update record; that behavior is unchanged
and separately tested. An oversized recognized shadow still refuses before any
erase, even when its sector contains such a record.

Only `firmware/loader/ldr_sample_bound.h` and `firmware/loader/ldr_core.c` change
production behavior. Immutable SPL/flash-head code, flash protections, sample
layout, application code, package bytes and published pages are unchanged.

## Evidence

| Check | Elite | Pro |
| --- | --- | --- |
| New regression against original source | 45 cases, 16 intended failures | 45 cases, 16 intended failures |
| Same regression against candidate | 45 passed | 45 passed |
| Independent ASan/UBSan replay | 45 passed, no stderr | 45 passed, no stderr |
| Existing interrupted-update suite | 21 sector interruptions + 2 final-handshake resumes passed | Same |
| Original native loader rebuild | Byte-identical to published ota.bin | Byte-identical to published ota.bin |
| Corrected native loader build | Passed, image 9,752 B; ota.bin 8,616 B | Passed, image 9,748 B; ota.bin 8,613 B |

Malformed-shadow cases that formerly returned `-20` at request 27 now finish at
request 1,804. Invalid active headers, oversized recognized shadows and corrupt
FITTAB remain rejected. Every rejection compares the entire simulated 1 MiB NOR
with its pre-call snapshot. Successful cases check protected regions, active
samples and the applicable shadow/record behavior.

The native code increase is 76 bytes for each model; compressed ota.bin increases
by 74 bytes. Both images remain within the loader's existing 0x14000-byte RAM
region. The build checks all nonempty sections are below XIP. Exact source hashes,
binary hashes and build output are in `native-build.json`.

`red-*.log`, `shadow-*.log` and `independent-*.log` retain the regression results.
Independent review covered these Git blobs:

- `ldr_sample_bound.h`: `f861bf2bf5c26cbb291f60e714a77984c3a60c1d`
- `ldr_core.c`: `7792a0aa8da6272ae64c6adce81d39ff981848ee`
- `ldr_shadow_admission_test.c`: `0c508fa3dfd89eb2e5d3dd2594b61f3612dc9d9c`

The original interruption test needs two sample-slot files. `make-resume-fixtures.mjs`
creates five deterministic synthetic zones at its required lengths. `resume-*.log`
records those runs. These are synthetic test inputs, not the owner's samples.

The `baseline/` folder contains a separately source-pinned reproduction and an
audit of all six published Elite/Pro 0.0.26, 0.0.27 and 0.0.28 packages. Their
catalog SHA-256/size, package CRCs, nested app CRCs and controller checks pass.
That reproduction intentionally requires the original source, not this correction.

## Reproduce candidate checks

From the repository root, using exact same-model package pairs identified in
`baseline/manifest.json`:

```sh
cc -std=c11 -O1 -g -DBOARD_SMK37=1 -DDNBOX_INSTALL_S1_906=1 \
  -fsanitize=address,undefined -fno-sanitize-recover=all \
  -fno-omit-frame-pointer tests/ldr_shadow_admission_test.c -o /tmp/ldr-shadow
ASAN_OPTIONS=detect_leaks=0 /tmp/ldr-shadow OLD.fwsc NEW.fwsc

node docs/installer/write27/make-resume-fixtures.mjs /tmp/ldr-samples
cc -std=c11 -O2 -DBOARD_SMK37=1 -DDNBOX_INSTALL_S1_906=1 \
  tests/ldr_test.c -o /tmp/ldr-resume
/tmp/ldr-resume OLD.fwsc NEW.fwsc /tmp/ldr-samples/slot1.bin /tmp/ldr-samples/slot2.bin
```

Repeat for Elite and Pro. LeakSanitizer is disabled for this host environment;
address and undefined-behavior sanitizers remain active. The ordinary full app,
audio and UI suites were not rerun for this two-file RAM-loader correction.

Native builds use the original `tools/build.py:build_loader` with the recovered
JieLi toolchain, BOARD=smk37, MODEL=elite/pro, `-DDNBOX_DIAG_S1_906_SPLIT=1`, and
`DNBOX_LOCAL_S1_906_PACK` pointing to the verified published split-bank payload.
The baseline build reproduces both original ota.bin files exactly; the same flags
and compiler were used for the candidate. No installable firmware release was
created or published.

## Current-device recovery is still unresolved

The physical keyboard's failing header, request addresses and return code were
not read. A bare count of 27 alone cannot prove this defect: the baseline includes
a deliberately corrupt FITTAB control that also stops at 27, with a different
return code. The real published package's FITTAB CRC passes.

A corrected ota.bin cannot replace an updater already running in stage two.
`ldr_session` reads ota_off/ota_len but does not stage or execute that replacement;
UPGRADE reruns its existing compiled checks. A browser retry therefore cannot
repair a persistent local-header refusal in the old loader.

The observed public page at nightly commit `616a1a8f58cff036ba6db8993eb7ed1c58cab68d`
pauses 0.0.28 and refuses blind split-loader recovery. That concurrent containment
remains intact. This work does not remove it or assert that a separate reported
FACTORY DATA startup failure is fixed.

Next: obtain the selected build and exact current keyboard display (UPDATE versus
DnBOX SAFE MODE / FACTORY DATA: REINSTALL), then qualify the applicable recovery
path. Retain the existing staged-loader and sample protections. Hardware actions
remain with the owner; no device was accessed or written in this work.
