# Packed mandatory boot data: actual native feasibility

A separately linked, staged diagnostic candidate packs only mandatory
low RAM text and initialized data. It keeps C1 code raw and leaves
conditional hot-code fallback, radio space, sample/FDATA sectors,
audio RAM, pool reservation, and waveform code unchanged. Both targets
reclaim 932 app flash bytes with this rather than relying on estimated
table/library savings. Pro free app XIP goes from 84 to 1,016 bytes;
Elite goes from 76 to 1,008. Guarded RAM reserve and its 688-byte
additional margin are unchanged. This is **code room**, not a large
real-time speedup.

The CRC32 and length check for each stream run at the existing boot
copy points, after CRT initialized stacks but before any consumer of
those ranges or C1 startup. The package tool generated the compressed
payload from the exact final linked section bytes and placed it in
ordinary app-owned flash. Decoder/metadata/header and a bounded
container are counted in the measured net savings. Raw .c1_text
retains its original independent copy and guard range. App/package
CRC and fitting checks remain in the same packaging pipeline.

Evidence:
- Independent final packed-image decode compares both Pro and Elite
  destination streams exactly to their final linked RAM code/data.
- Staged Pro and Elite strict virtual boot then #827 + Chicago clean
  workload: 671/671 scored independent refills each, no XRUN or guard,
  entire exact baseline PCM on each. Pro peak 10.138 ms; Elite 10.099 ms.
  Virtual NOR unchanged. One different matched fixture only.
- Pro injected invalid **inner CRC** with freshly regenerated valid
  outer package. Passive virtual trace observed the complete existing
  recovery-mode token at native boot before normal USB/playback
  admission. Virtual NOR unchanged. The emulator repeatedly reentered
  recovery and eventually exhausted a raw tracing file; the scoped
  initial rejection was witnessed, not end-to-end updater recovery.
- Elite linker/checks completed; the first package output write hit
  scratch ENOSPC. The same byte recipe was proved against the entire
  Pro package and rerun for Elite. No device was contacted.

This is an isolated experimental patch, not selected firmware.
Still required before any promotion: dense and broad unlike A/B on
both boards, broader reset/bootloader/installer qualification,
timing under authored ARP, and payload/input identity checks in the
full production packaging path. No installer, Nightly or device change.

## Dense Pro control

Under the identical two-kit dense #656/#627 tape, boot packing changes 15.079 to 15.077 ms. PCM is byte-identical; all 352 failed edge IDs, 176 XRUNs and one guard are unchanged, relative cadence identical. Absolute DMA arm moves by 2,032,825 emulator eighth-ticks (~0.706 ms) due to boot; this is not an exact absolute-phase or full qualification proof. The staged virtual NOR was hashed before and after and was unchanged. Host storage prevented redundant final NOR output only; completed DMA/PCM/RAM verified separately. Not a speedup.
