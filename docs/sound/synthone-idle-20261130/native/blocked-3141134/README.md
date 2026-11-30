# Blocked native checkpoint — 3141134

This build passes native size and RAM gates but fails native execution. It is
preserved as a regression checkpoint; **no performance result from these runs is
accepted**. The exact source, hashes and build fit are in [metadata.json](metadata.json).

The Elite INIT run faults on its first audio callback. The Elite factory-0 USB
run faults at the same instruction, reboots, and subsequently runs after its
scheduled note events have passed. Both DMA traces fail the no-reconfiguration
requirement. The cold batch stopped at the first failure; Pro cold cases were
not run against this image.

| Captured value | INIT | Factory 0 with USB |
| --- | --- | --- |
| Fault PC | `0x01c6e87e` | `0x01c6e87e` |
| Saved return | `0x01c25f6e` | `0x01c25f6e` |
| Fault vector | 1 | 1 |
| Debug cause | `0x1000` | `0x1000` |
| Uptime at fault | 678 ms | 700 ms |
| Completed callbacks before fault | 0 | 0 |

Independent target disassembly explains the addresses: the render island is
copied by delta `-0x3f8180`, but its direct relative call to the new helper outside
that island also shifts the helper target. `silent_history` belongs at XIP
`0x020669fc`; the copied call lands at `0x01c6e87c`, inside the effect-data pool,
and faults two bytes later. The saved XIP return `0x0201e0ee` transforms to the
captured `0x01c25f6e`. The fix under preparation uses an explicit absolute XIP
entry for calls across that boundary.

The two case directories preserve decoded failure records, callback CSVs, full
DMA traces, runner logs and assertion output. Raw application, ELF, virtual NOR,
RAM and PCM captures remain outside this text-only packet; their SHA-256 hashes
are recorded in each `failure.json`.
