# Pro LLVM copied-code retained relocation census

Rebuilt exact source `e50ceae7a118fe44b743a7ff13dcf8cf2efed236` with the
[original compatibility patch](../pro-compiler-compat-scratch.patch), standard
Pro nightly-direct flags and SDK, LLVM 23.1.6-2, upstream ISA drop-in
`058b89bb835d12b194a9f13f51ec153c1d6cc24b`, and
[the retained-relocations wrapper patch](retained-relocs-wrapper.patch).
The wrapper normalizes the original single-dash vendor linker plugin flags and
adds `--emit-relocs` to the application link only. Set the wrapper's include
folder to the same JieLi standard headers as the prior paired build. Retain the
published LLVM archive checksum, Fittab and nondefault Synth One flags from
the linked reproduction. App was 543,588 B with 9,084 B app flash spare,
688 B pool margin, and unchanged build/ROM checks passing. The existing
copied-layout/playback gate is not passed.

| Retained references in copied code | Count |
| --- | ---: |
| Direct branches or calls within the active copy | 221 |
| Relative branches or calls leaving the copy | 304 |
| Of those outside the copy, directly reachable after relocation | 28 |
| Of those outside the copy, beyond range after relocation | 276 |
| Absolute immediates | 535 |
| Of those absolute immediates pointing into the original copied-code span | 41 |

The 276 far instructions use 135 distinct targets. An estimated 540 B of
deduplicated low-XIP veneers plus 2,432 B of simple 8-byte SRAM fixup records
would be 2,972 B before code, alignment, or any other changes. All far sites
share an upper veneer reach of 0x0200804C in this exact layout. This is not a
reserved or proven installed region. Reserve a real span before the copied
range, relink, and recompute all entries after layout moves.

Run the pinned independent ISA codec alongside the exact diagnostic ELF:

```sh
PYTHONPATH=/path/to/pi32v2-isa python3 census.py /path/to/x0x.elf > census.json
```

Use plain Python, not `-O`. [Summary](census-summary.json) identifies the ELF
and addresses. Digest of complete sorted JSON:
`a2dc507322682ecf9894a6d1e99ee04c1b98c94b25239494b5e8e6093d72a827`.
Changing one displacement byte at the real Timer5 call fails the
relocation-to-symbol check instead of producing a plausible report.
Both decoded branch destinations and absolute operands are checked against
the retained entries. No permanent-to-lease direct relocation appeared.
The report does not certify switch tables, raw local branches, indirect calls
or use of the 41 absolute function addresses; prove those independently.
The next gate is a relinked opt-in full Pro candidate with the original XIP
copy unchanged and SRAM patches applied before the relevant bounds/data are
published, then strict boot and playback in the emulator. No device writes.
