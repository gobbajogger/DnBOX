# Lossless boot-copy payload: fit feasibility, not a firmware change

Measured on the pinned Pro/Elite diagnostic build used by #1038. This
tests a different space donor, not another use of already-consumed
909 tanh packing, Delay cold-code relocation, or a sound change.

| Mandatory initialized section | Baseline bytes | Bounded LZ stream, both boards | Gross difference |
|---|---:|---:|---:|
| Low RAM code (.ram_text) | 2,748 | 1,899 | 849 |
| Initialized data (.data) | 632 | 178 | 454 |
| Second-core text (.c1_text), leave raw | 608 | 598 | 10 (not counted) |

Both exact board data hashes, section streams and invalid distance /
truncated cases pass the bounded host C decoder. The separately
compiled native Pi32 decoder is 170 bytes, with no unresolved library
helpers. The two useful streams offer a ceiling of 1,303 gross, or
1,133 before call/check/header/alignment overhead. Not yet verified
linked headroom, RAM relief, or audio-cycle savings.

## Smallest safe integration design

- Keep existing VMAs and exact final relocated bytes of .ram_text,
  .c1_text and .data. Keep C1 text raw and retain the combined guard
  window. The stock boot loop's _rt_end spans through C1 text, so
  distinguish the first initialized range with a separate end.
- Reserve app-owned XIP for the two bounded streams. Never hide them
  in sample/FDATA, Bluetooth, installer, or other protected sectors.
  Leave conditional RAMHOT's XIP fallback, all pools, the audio buffer,
  and delay ring untouched. Post-link truncation does not relocate
  the old raw load addresses and is not a valid package.
- Put the decoder in normal XIP. Call at existing init sites after
  crt0 sets both stacks, before mailbox access, first use of copied
  code or start of CPU1. Confirm pre-unpack calls and relocations in
  the exact native disassembly, no initialized globals or library
  helpers, and a safe recovery path for bad streams.
- Use an immutable, checked two-pass build: pack the final relocated
  section bytes, decode and compare each stream offline, enforce
  source/destination bounds and real linked XIP fit, identical RAM
  guard ranges and unchanged loader package format. Validate complete
  regenerated app/FWSC/CRC linkage, boot and accepted playback on both
  models in the emulator, plus safe corruption rejection. No device
  writes. A measured code-space gain would enable larger DSP work; it
  would not by itself reduce the worst playback refill.
