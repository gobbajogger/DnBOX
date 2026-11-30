# Stock Synth One without a bundled bank

Based on bb3173f, the direct-DMA verification checkpoint. Default SMK-37
Elite and Pro still select compact Synth One, its effects, and the existing
ARP path. The factory picker now exposes INIT only for Synth One. Chicago
and Miami are unchanged. No legacy project migration is included for this
unreleased configuration. Historical pack tools and tests remain for
reproducing archived measurements.

The firmware and updater no longer reserve or install FDATA (type 103).
The 15 former factory sectors return to BREAK slot 2, growing it from
60 to 120 KiB. Slots 1 and 3 and the application window keep their sizes.
This is sample capacity, not yet a production shared-preset allocator.

Native diagnostic builds with the checkpoint's direct settings:

| Board | App bytes | XIP free | Pool free / above reserve | FDATA |
| --- | ---: | ---: | ---: | --- |
| Elite | 549,956 | 2,716 B | 8,880 / 688 B | absent |
| Pro | 549,948 | 2,724 B | 8,880 / 688 B | absent |

Both local packages passed file CRC and embedded slot map inspection. The
host INIT test played six notes through the compact runtime with no silent
or nonfinite output, kept the Chicago/Miami counts, and rejected a retired
preset ID. The FDATA package, locked settings and flash map tests passed.
The archived preset-518 replay requires the old bank; its timing receipt
does not qualify these new builds. No install or publication was performed.
