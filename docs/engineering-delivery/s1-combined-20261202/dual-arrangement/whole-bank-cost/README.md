# Synth One whole-bank timing screen and full-arrangement matrix

This is a measured screen of the factory bank, not a claim that desktop
times are SMK deadlines or that every factory patch was played on hardware.

The same pinned 906-preset pack was run on the wetjoined reference and
the onsetsplit candidate (shared exact BLEP edge leaf). For each build,
the Linux serial host engine times 64 512-frame slices: 16 onset,
32 held, 16 after note-off. Each 512-frame slice is two 256-frame render
calls. Notes are 48, 52, 55, 59, 62, 65 at velocity 88. The preset and
arena are reset for each trial, with four 256-frame idle warmups.
Three permuted scans cover each program. CSV values are median thread
CPU nanoseconds for within-trial tail percentiles: onset and release
p90, held p95. Note event handling itself is outside the timer. The
host has no second render worker, does not run authored ARP, and does
not run the drums, BREAK or Chicago test layers.

Both builds were checked twice for sensitivity to x86 denormals:
one pass with process-default floating-point behavior and a separate
timing-only pass that sets x86 FTZ and DAZ. Those settings do not touch
the native firmware or the independent exact-output host tests. The
different shortlist order is why neither is a native cost ranking.
The fixture keeps presets' own Delay/Room settings and assigns the same
arrangement to every native case; it does not turn effects on for dry
presets or turn a mono patch into a polyphonic one.

`rank.py` forms the union of the top three for each stage/build, the
strongest per filter/BLEP bucket, and historical controls.
`shortlist.txt` plus `coverage-add.txt` gives matched Elite and Pro:
30 primary presets plus four added phase/family cases (#202 six-voice
plain HP, #624 and #798 band-limited BP held, #863 band-limited BP onset).
The #900 entry in coverage-add merely completes its missing Elite row.
`new-ftz.txt` adds 20 Pro-first sensitivity cases. The native single
tests are the held-six-key, Chicago mixed arrangement with both kits,
BREAK, five installed loops, and the same 909 send. ARP is intentionally
off only in these held-note comparisons; dual authored ARP is a separate
native test.

To reproduce, place these scripts as `costscan/` alongside `src/` in the
prior direct-refill workspace, restore its model blobs and source builds,
and build fixture.c with the existing project fixture command instead of
the wet-only source. `native-summary.py` accepts the witness-score.py
output and refuses to report a row without runtime load and DMA proof.
Use the same target ELF across all presets on each model. A release pass
requires at most 10,809 us, zero guard, zero firmware XRUN and zero
independently failed DMA edges. A guarded peak may report reduced tail
work later in a run; it does not establish full-tail equivalence or
qualify a release. No physical keyboard writes or publication.
