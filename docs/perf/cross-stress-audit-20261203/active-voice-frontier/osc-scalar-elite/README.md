# Scalar oscillator, Elite linear-only reverb baseline

The unmodified Elite A/A reproduced the canonical app and all text, data and core code components byte for byte. The B app freezes every object except `original/s1c.o`; the only changed source is the previously documented scalar-output oscillator experiment. The Elite base includes outlined linear global reverb but not the Pro-only compact meter. App flash free is 512 B versus 480 B, with unchanged 688 B pool margin over the fixed 8,192 B reserve.

The reverse wet #827/#627 fixture uses the same project, actual 12 ordered note messages, six held voices per lane, both Room and Delay on both lanes, both drum kits, five BREAKs and the same relative DMA cadence. Strict native emulation, unchanged virtual NOR. Peak 12.241→12.114 ms, firmware XRUNs 76→50, independent missed refills 148→99 out of 669 (54 newly failed physical ordinals, 103 recovered), one guard activation each. Full audio parity is not claimed on dropped runs.

Full independent trace and native activation were scored from losslessly streamed PCM/RAM captures. The clean 24-second control is a separate comparison, not included in this result. No broad qualification, default, hardware or Nightly change.
