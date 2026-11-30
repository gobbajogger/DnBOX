# Copied-code qualification of the split-bank prototype

Apply `relocation-closure.patch` after `seeded-native.patch`. The original
split-bank image linked, but the full public DMA witness saw disarm and a
reset. The independent static audit rejected it: 21 relative branches
left the copied delay-backed code. Six compiler-generated symbol suffixes
had advanced after adding the pack reader. The split reader itself also
needed to be placed inside the copied span.

The corrected prototype matches each helper family by linker section rather
than hard-coding LTO's number, and explicitly places both new readers. The
two independent instruction decoders agreed on 7,059 relative control
transfers on both Elite and Pro. Both copies close: 36,888 B permanent,
98,248 B delay-backed, zero queued audio bytes. XIP still has 1,052 B
Elite / 1,060 B Pro, and both retain 688 B above the pool reserve.
This fixes the static invariant; only fresh uninterrupted heavy playback
of the corrected ELF qualifies timing. This remains a seeded diagnostic
and cannot be installed by the stock updater.
