# Permanent-only copied code on the accumulated Pro image

**Dry link and relocation census only. Do not boot this layout or enable the copy.** No guard/copy code was changed. The accepted emulator image remains the flash-executing [integrated-good profile](../README.md). Aim: remove actual hot XIP work without treating newly available data SRAM as an executable region or letting radio-writeable memory into the execute window.

A dry build of the guarded-Phaser integrated native Pro keeps the same 549,064-byte app, **3,608 B of app-flash headroom**, and the full 158,400-byte Delay ring. It places only the prospective guarded code in the high contiguous region:

| Proof target (half-open) | Exact linked bounds |
| --- | --- |
| Native Bluetooth data, not executable | 0x01C02800–0x01C04D34 |
| Actual audio mix buses, not executable | 0x01C05800–0x01C06800 |
| Startup/Core 1 executable prefix | 0x01C08000–0x01C08CF0 |
| Proposed permanent audio copy | 0x01C09400–0x01C12288 (36,488 B) |
| Delay ring, data only | 0x01C12288–0x01C38D48 (158,400 B) |

Normal linker/layout/ROM checks pass. The previously harder all-copy solution repaired both the permanent code and optional executable Delay lease. For this next step fix only the permanent slice and leave the lease disabled.

- 87 internal relative transfers remain within the permanent copy.
- **92** relative transfers leave it: 7 directly reachable, 85 far but only **30** unique veneer targets.
- **Zero** direct permanent-to-lease transfers. This does not certify indirect branches or data/table references.
- 278 absolute immediates in the permanent section; **32** point into an original copied range. These still need explicit per-use classification, including intentional XIP-call, overlay/lease data, and indirect targets.
- Native machine code decoded independently against all retained relocations. Changing a real branch operand caused the expected fail-closed mismatch at `0x020001CA`.

At eight bytes per outgoing record and four per deduplicated veneer, the first nominal table/veneer budget is **856 B**, before validation code, headers, low-XIP reservation, alignment and the absolute-operand audit. This is sizing evidence, not an installed table or permission to run it. Relink, re-census and prove the exact branch range after reserving a real low-XIP span.

## Reproduce

Use the current integrated guarded-Phaser [source profile](../README.md), same LLVM drop-in and SDK, and apply `permanent-prefix-dry.patch` to a disposable copy. In the pinned upstream wrapper, inject `--emit-relocs` into only the application ELF link (as in the [older census procedure](../../../s1-combined-20261202/dual-arrangement/three-minute-soak/llvm-copied-branch-probe/census.md)); do not alter any loader or ordinary link. Use `census.py` here with the archived `disp.py` and the pinned independent ISA decoder from that procedure. The [summary](permanent-summary.json) and [full 92 permanent outgoing rows](permanent-outgoing.json) pin the checked ELF.

**Next gate:** allocate the real veneers/table, verify reference classes and address boundaries, patch only checked SRAM bytes before enabling the PC window, leave the Delay lease unexecutable, then exact same-image cold boot and paired heavy audio. Only consider radio-on timing once the calibrated native radio bridge protects all DMA writes and preserves exact event timestamps. No protected bounds relaxed or guest boot attempted on this dry layout.
