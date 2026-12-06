# Plain02 on fixed64: Pro diagnostic fit result

The only combined trial used native_plain02_fixed64.sh, exact archived Pro
fixed64 donor ELF 66ed4ea702912ee3a16dff32c12a97956d8b7949125ad32369870c96e943e339,
and original packed-room+frame-noise build flags with the two additional
DNBOX_DIAG_S1_PLAIN02=1 and DNBOX_DIAG_S1_PLAIN02_ENV_XIP=1. Fixed64 is
enabled by its audited environment switch. No generic minsize attribute.
Donor source/generator hashes, settings, flags and source tag are checked;
linked app.ld and generated Chicago p_a.h/p_e.h match donor exactly.
All artifacts are private, not a release or Nightly package.

| Native metric | Matched fixed64 donor only | Candidate |
|---|---:|---:|
| XIP free, bytes | 1044 | 628 |
| Permanent hot code, bytes | 51188 | 51196 |
| Leased hot code, bytes | 84856 | 84856 |
| Delay ring length, bytes | 158400 | 158400 |
| Pool margin over 8192 B reserve | 688 | 688 |
| Software audio queue bytes | 0 | 0 |

Permanent RAMHOT has only 4 B slack. Independent decoder validated 6990
candidate transfers. Both 4 KiB DMA banks unchanged (8 KiB total). Ring moves +8 B
within its valid range, with no shrinking. XDATA/FITTAB/FDATA all fit.
Cold XIP addresses 0x02066f00 (osc pair), 0x02066fc0 (attack mode
coefficient), 0x0206701a (unusual envelope state) are loaded as absolute
constants and reached via indirect register calls in final Pi32 r3
disassembly, not copied relative branches. Env helper remains resident
at 0x02006b54, 312 B (donor 540 B); generic 3468 B (donor 3234 B).

Candidate ELF SHA256 a39393341506b602820778be3e05510de414c2626026f621d1cb5fa34249e412
and FWSC SHA256 99749123e96a1badf4b653f146222eb24c1ba546bb7e60c1c1c2165e150c7fea.
No emulator or device playback, native PCM/state or performance measured.
Strict audio timing must compare against the exact donor-only ELF after
the separate donor-only regression is explained. Attribution still needs
matched env-only versus env+leaf controls. An env-split-only.patch was
prepared from the same source with DNBOX_DIAG_S1_PLAIN02_ENV_XIP only,
and was not linked. Do not ship this candidate or call it a pass.
