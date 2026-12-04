# Single Pro emulator candidate: all currently audited additions + permanent SRAM

Based on the [measured accumulated profile](../recovered-restack/README.md) at `4cd6e9c40420d17cea7b8f4ed2bf92c77b025ce1`. This opt-in image includes the earlier retained DSP work, global reverb, oscillator output/inline changes, the two additional exact attack-envelope and square-sub oscillator shortcuts, LLVM/native Bluetooth, and permanent hot code in protected SRAM. It never leases Delay RAM for execution. This is a Pro emulator checkpoint, not a release or installable artifact.

The attack and square-sub variants rebuilt together in a matched layout, 550,172 B of 552,672 app bytes, 2,500 B available. Both new shortcuts together matched the existing host PCM and typed state on 906 presets plus 14 live edits. Historical variants cannot be added twice, and conflicting or demonstrably regressing paths were not forced into this build.

## Exact combined boot receipt

- All-in ELF `b435f812a48c84b8f9c3bb53a80fb35f2ef42dc8f4ae7011b8c105178b0ff840`, package `fd6bd207f84d8bd6fdcbd06ba91b6491b546a4046eb35e4880799b4fb514adfb` (not redistributed).
- App 552,100 B; 572 B free, ordinary SRAM 95,456 / 99,840 B and audio pool 123,728 / 132,864 B. Bluetooth data/buffers remain independently mapped and outside the executable range. Delay ring remains 158,400 bytes.
- Permanent copy `0x01C09400..0x01C128E0`, 38,112 bytes, no lease. Final ELF validates all 89 branch replacements via 28 veneers; 35 strong dispatch-domain markers (26 SRAM, nine original XIP). All 32 absolute references into the flash source shadows resolve to exact reviewed whole-function entries. Broadening a writable range and unsafe blanket pointer rebasing are not used.
- [Calibrated 5.5-second idle boot](idle.json) confirms USB, 0/427 missed scored refills, XRUN and overload guard zero, unchanged virtual NOR, nonzero published SRAM delta and byte-for-byte match of the entire patched copy, independent of the linker exit status.
- [Completed heavy A/B](results.md) confirms the all-in image improves both one-minute Pro orders and passes the #900 + Chicago timing control. The 12-voice release gate still fails. No device writes, active radio-on timing, or defaults changed.

## Reproduce

Use the exact base and established LLVM/SDK/native-radio pins and [matched compiler options](../recovered-restack/matched-settings.json). Work in a disposable tree. Substitute a chosen absolute, whitespace-free lab root for `@DNBOX_LAB_ROOT@` in [all-in.patch](all-in.patch), then apply once to the base. Place the tools in the lab root's `all-sram-plan` directory and the pinned PI32 ISA package on `PYTHONPATH`. Ensure the wrapper retains relocations **only** on the application ELF link. A different path string can change the DNR3 build ID; use verified source/object pins and recensus addresses, not hard-coded branch constants.

1. Empty the `markers.ld`, `fixups.ld`, and `veneers.ld` includes. Build with [discovery flags](all-sram-discover-flags.txt) and `DNBOX_PERM_STAGE=discover`; no package is produced. Run `domains.py DISCOVERY_ELF --emit markers.ld`.
2. Build with [all-in flags](all-sram-flags.txt) and `DNBOX_PERM_STAGE=blank`. Verify markers with `domains.py BLANK_ELF --check`. Run `census.py BLANK_ELF > census-blank.json` and `reserve-permanent.py BLANK_ELF > branches.json`; run `emit.py`. Do not boot a discovery or blank image.
3. Build with all-in flags, `DNBOX_PERM_STAGE=verified` and `DNBOX_PERM_BLANK` set to the absolute blank ELF. The builder checks final addresses, exact marker uses, flash fallback bytes, veneers, records, arenas, and full Delay before making a package. Boot only into the calibrated isolated emulator using the prior native staging recipe. Require exact patched SRAM bytes, unchanged virtual storage, zero idle failures and no lease before heavy tests.
