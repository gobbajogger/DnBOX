# Plain02 exact-base Pro native size trial

Run from this directory: bash native_plain02.sh 0, then bash native_plain02.sh 1.
The opt-in source diff is disabled by default, and never uses the Chicago
table donor. It builds in a private workspace source overlay, with the pinned
0.0.31 nightly-direct-pro, exact packed room/frame-noise flags, FITTAB in app/
RODATA, no shared generation-cache writes, and native JieLi toolchain.
The private builder skips only persisting the unused 8.4 MiB full listing;
the verifier still sees the unchanged in-memory disassembly. No release,
Git operation, device write, or emulator playback was performed.

## Off control

Unpinned opt-out generated a different DNR3 build ID since build.py hashes
link input paths/objects in the isolated workspace. Full binary diff showed
one app word and four ELF words (16 bytes), all equal to that generated ID;
associated DNR3/FDATA data had two ID words and no other differences.
In the repeated control only, the private builder pins the archived ID
0x30c459dc while linking the truly recompiled app. Native ELF reproduced
a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a;
app binary reproduced 6607ea8190630d61cc8398f40eecb3bc48ff7c7dfd7fe5e5e48e5eca5b026608.
Exact sha listing and cmp are from the invoked script, not normalized notes.
Linker script and untouched Chicago generated coefficient headers match.
Baseline: XIP 84 B free, 51,188 B permanent, 84,816 B delay-backed code,
zero audio queue bytes, 688 B pool margin, 6,992 relative transfers validated.
The candidate uses the regular automatic DNR3 ID, not that seed override.

## On result: rejected before any executable/package

- Native link overflows XIP by 328 B; 412 B net growth versus 84 B free.
- Linker independently rejects prepared voice/controller RAMHOT, global
  delay ring and audio-buffer/CRT safety. Ring starts 0x1c1499c vs baseline
  0x1c147f4 (+424 B), ends 0x1c3b45c vs 0x1c3b2b4 with the exact
  aligned budget boundary; see the actual linker symbols for exact endpoints.
  The rejected ring overlaps .data from 0x1c3b300 through 0x1c3b45b (348 B).
  Observed start movement implies 412 B over the 51,200 B permanent code overage given
  the measured baseline permanent figure; no linked candidate map exists.
- No valid enabled ELF was produced; candidate lease closure and pool
  margin are therefore not established. Opt-out closure is established.
  Do not replay the rejected source or repurpose an old package output.
- No threshold, quality, pool reserve, flash layout or buffer reduction was
  attempted. A smaller implementation must address both flash and permanent
  RAM, not merely add external XIP capacity. Keep host exact evidence but
  tag this version unshippable / no real-time result.
