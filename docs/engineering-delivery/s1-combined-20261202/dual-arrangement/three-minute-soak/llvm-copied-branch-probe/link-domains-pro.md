# Pro LLVM: preproved copy domains

Opt-in sandbox only. The previous emulator-booting LLVM variant checked each
entry target against RAM-copy boundaries at runtime. The replacement uses a
linked 0/1 marker, checked against the entire function's exact address range,
to select whether to apply the copy delta. An XIP entry stays at its original
address. A permanent marker cannot choose the reclaimable lease. A lease entry
uses the existing volatile lease delta, which becomes zero at retirement.
The relative-call SRAM fixups and independent DMA gates are unchanged.

The Pro native linker verified 51 distinct live markers (40 reside in their
requested copy, 11 use XIP), 83 actual immediate operands, 304 relative fixups,
and 138 veneers. The final link must define each marker exactly once as a
strong absolute symbol. The normal build is unchanged; the opt-in diagnostic
refuses to package its blank/discovery links. Before local package creation,
it verifies the exact retained marker uses and materialized relocation plan.
Missing relocation coverage, corrupted marker immediate, weak undefined
bootstrap, Python optimization mode, and straddled functions were rejected.
This is not a shipping packaging approval.

## Same-input Pro smoke before and after

The fixtures use strict 5.5 s cold runs, identical model, journal per pair,
USB MIDI schedule, published loader and Bluetooth controller. Terminal
ELF-derived readback confirms the programs, six held inputs per lane, both
effects, five BREAKs, all 11 rows in each kit, and both authored arps active
in #35/#38. Guest DMA arm moves by 47–49 us. These are not exact-phase timing
comparisons or release stress passes.

| Heavy scene | Peak, runtime bounds → linked domains | DMA failures of 404 | XRUNs | Guard |
| --- | --- | --- | --- | --- |
| #867 / #900 held | 14.643 → 14.514 ms | 92 → 92 | 46 → 46 | 1 → 1 |
| #900 / #867 held | 14.392 → 14.272 ms | 92 → 92 | 46 → 46 | 1 → 1 |
| #35 / #38 authored ARP | 11.632 → 11.590 ms | 2 → 0 | 1 → 0 | 1 → 1 |

Both held-order pairs retained identical PCM and per-edge coverage, physical
failed-edge IDs, and active/retired fingerprints for all 406 witnessed flips.
ARP PCM differs and 11 edge rows differ, so the two recovered edges do not
prove audio parity or causal speedup. All three samples still miss the release
bar (at most 10.809 ms, zero guard and zero missed refills). Authoritative
JieLi remains the supported compiler. No resets or physical work.

App bytes: 551,280 → 549,524 (−1,756 B), 3,148 B remaining and 688 B pool
margin. The source-matched JieLi smoke app was 550,860 B. The final strong
ELF SHA is `554b8ea904e0be7abe9f47413ace60d2c6adaab8a02ccf2d021f79be474454ab`;
its exact classified [51 markers](strong-blank.json) match the blank link.
See the earlier [materialized build](materialized-pro-boot.md) for pins.

## Scratch reproduction

After compatibility and materialization patches, apply
[scratch-link-domains.patch](scratch-link-domains.patch), add
`-DDNBOX_DIAG_LINK_DOMAINS=1`, and set `PYTHONPATH` to the pinned ISA checkout for
all passes. The scratch build uses the same /tmp/dnbox-census layout as the
materialization proof. Initially `copy-domains.ld` may be empty only in a
discovery build with `-DDNBOX_DIAG_DOMAIN_DISCOVERY=1` and
`DNBOX_COPY_DOMAIN_STAGE=discover`. Build the ELF and run
`domains.py ELF --emit /tmp/dnbox-census/copy-domains.ld`.
Without the discovery flag, link again with `DNBOX_COPY_DOMAIN_STAGE=blank`
and the original blank fixup/veneer includes. Run `domains.py ELF --check` and
`materialize.py ELF /tmp/dnbox-census`. Rebuild with
`DNBOX_COPY_DOMAIN_STAGE=verified` and `DNBOX_COPY_DOMAIN_BLANK_ELF` pointing
at that exact blank ELF. Only the last step creates the local package after
domains and materialized-plan checks. Use the same virtual seeds and witness
as the prior proof. No physical writes or publication.
