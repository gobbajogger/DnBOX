# Early BREAK with the adaptive planner

This tests whether the live-ARP early BREAK decoder placement can run when
the scheduler can choose its own assignments. The normal guard, hardware,
and independent DMA witness were not tested. No product build is selected.

The source for the paired Pro replay is the parent early BREAK diagnostic.
The only build-recipe change is removing `"-DX0X_CORE_PLAN=3",` from
`guarded-dsp/build-diagnostic.py`. Specifically retain
`DNBOX_S1_SKIP_FIXED=1`, the existing worker flags and all full-tail flags.
The unchanged staging script creates two images from the same linked ELF;
only `eng_live_break_routing` changes, from 1 to 2. Run the parent
strict 360 MHz, 512-frame Pro live-ARP replay with the original input tape.
Run `fixture/build-project-builder.sh` **before** `guarded-dsp/build-layouts.sh`:
the serializer also emits a default layout, which would otherwise overwrite
the layout for the diagnostic-specific Synth One fields.

For the separate route witness, apply `route-counter.patch` after the
parent BREAK patch, build once with the original recipe and once without its
fixed mask, and stage each with the early route enabled. Read the counters
from the matching verified replay and ELF:

    python3 route-counts.py EXACT.elf REPLAY_DIR --shift 0

The counters are nested: eligible live-ARP/BREAK frames of spans at least
128 frames, reverse-808 two-kit mask, admitted peer Chicago, and execution at
the new BREAK call site. This is separate from `eng_break_early_frames`, which
also counts older paths. The probe changes native code layout, so discard its
timing. The reader rejects mismatched ELF identities and uninstrumented builds.
For the uninstrumented 24 s combined repeat, also apply the parent's
`locality/deep-ring.patch` and `locality/room-hot.patch` and use
`locality/combo-flags.txt` with `locality/chi-settings.json`.

## Result

With only the fixed mask removed, Pro 8 s changes from **15,433 µs / 113 firmware
XRUNs** with the route off to **14,961 µs / 108 XRUNs** with it on. These two
uninstrumented images differ by one data byte. Both verified the wet workload,
six live ARP notes, both 11-row kits, active BREAK, and unchanged NOR. The peak
improvement is 472 µs within this pair, not an improvement over the historical
fixed-mask run. The 10,809 µs target is still 4,152 µs away.

At the separate instrumented stop, the adaptive plan selected the two-kit
mask, peer Chicago, and the new site on all **73,730 eligible frames**. The
fixed-mask witness selected the route on all **73,218** of its eligible
frames. Each workload verified and both reported zero peer Chicago rollbacks.
This shows the adaptive planner did not block this route **in this replay**;
the results do not certify timing with ordinary load protection or for
projects in which this route is ineligible.

The uninstrumented 24 s adaptive ring/Room/Chicago combination verifies the
same full wet workload, but reaches **15,579 µs / 799 XRUNs**, versus the
archived fixed-mask combination's **15,018 µs / 767 XRUNs**. Do not carry
the combined fixed-mask gain into a release estimate. The passive wet-state
check confirms the same 2,152-byte delay pool, 84-frame history stride and
704/368 live words, plus the same four Room line lengths. It does not prove
native PCM equivalence. The old emulator reports zero skipped cycles for
all the new replays, but does not independently witness DMA coverage.

Keep the overlap as a diagnostic only. Do not redo the old dry optimization
that removes the adaptive search: the original fixed-mask wet build already
compiles out the search. The next performance candidate must address the
larger flash working set, and be tested separately on both models with the
independent refill witness.
