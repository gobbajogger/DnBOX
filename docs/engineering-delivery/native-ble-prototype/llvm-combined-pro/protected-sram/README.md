# Contiguous protected SRAM placement, native LLVM Pro

**Source-only dry link. Do not boot, flash or ship the SRAM arm.** Kept
the previously working flash-executing native Pro control separate.
No playback-speed or native radio qualification is implied.

## Actual linker results

With the previously pinned native radio and PI32 LLVM 23.1.6-2, both
scratch arms passed normal build and ROM checks. The radio remains an
emulator-only diagnostic, and the decoded legacy controller slot is
empty. Scratch firmware base is e50ceae7a118fe44b743a7ff13dcf8cf2efed236;
historical pool checks in that isolated base do not undo the newer
draft pool policy. Both link maps use 123,728 B of 132,864 B of pool
(9,136 B physically unallocated). The layout change itself does not
reallocate any of those bytes.

| Address range (half-open) | Diagnostic SRAM arm |
| --- | --- |
| 0x01C02800–0x01C04D34 | 9,524 B native Bluetooth data; non-executable |
| 0x01C08000–0x01C08CF4 | 3,316 B flash-service and Core 1 code |
| 0x01C08CF4–0x01C12090 | 37,788 B permanent hot code; contiguous with the preceding code |
| 0x01C12090–0x01C38B50 | Full 158,400 B Delay ring; not executable in permanent-only mode |
| 0x01C38B50–0x01C3B2C0 | 10,096 B until CRT status, not claimed as reusable |
| 0x01C462D8, 8,192 B | Existing double-buffer address unchanged versus scratch XIP control |

The linker keeps the Bluetooth data and low scratch region outside
the single SRAM PC window. It also checks the hot/code and Delay
boundary. Source/configuration memory still requires a runtime
verification of CPU/peripheral write guards and the lease retirement
transition. No controller SRAM is counted as executable.

XIP control ELF: `3988cfe914d54f2ea86681b8a627d4ac6eb07b5fa4f00a68f39186cfff2eb8ef`.
SRAM arm ELF: `43481c270e4cd69274cfac5725de4c03e2e5b3c62a384bf5e5e4623abd49d213`.
App bytes 552,532 → 552,536, leaving only 136 B app flash in the SRAM arm.
This is a geometry/correctness gate, not a measured audio speedup.

## Why the SRAM arm cannot run yet

The offline tool decoded 1,052 retained relocations in the permanent
and optional lease copies. 301 relative transfers leave those copies:
84 permanent and 217 lease; 267 of the 301 cannot directly reach
their original targets from SRAM. The 41 absolute references to
copied addresses need their existing per-use audit. Never enable the
delta on these uncorrected bytes. The earlier LLVM repair table
would not fit the remaining app flash as-is. Investigate fixed-VMA
placement of a small verified hot group, or budget verified compact
fixups without changing any protected partition. Use exact phase and
PCM/state parity on the same heavy tape before accepting a result.

## Repeat the layout proof

Run `CC=/path/to/pi32v2/bin/clang LD=/path/to/pi32v2/bin/ld NM=/path/to/pi32v2/bin/nm python3 -B validate.py`
from this directory. The reduced fixture accepts two representative
maps and rejects offsets that would overlap radio, the prefix, or
CRT status, as well as a reduced Delay ring. It is not a guest.

For the dry build, use the [radio source inputs and combined build](../README.md),
the [startup/role correction](../defer-and-select-peripheral.patch),
and its verified radio object recipe. Use the same LLVM drop-in
with retained relocations and Pro direct settings. The local flags
were the draft's `generic-outline-flags.txt`, plus `DNBOX_DIAG_NATIVE_BLE=1`
and `DNBOX_DIAG_NATIVE_BLE_VIRTUAL=1`; add `DNBOX_DIAG_SRAM_EXEC=1` for the
dry link and apply [dry-link.patch](dry-link.patch) on top of the control.
The offline retained relocation census was the previous independent
decoder with its expected run base changed to the exact linked
`0x01C08CF4`. Source and test files only: no firmware image, flash
change, or support default is included.
