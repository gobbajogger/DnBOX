# Native 906-entry test profile

Apply `seeded-native.patch` only in an isolated emulator checkout descended
from 8fef05f9967d555626e91e4295dc0175891fd352. Add `-DDNBOX_DIAG_S1_906_SPLIT=1` to the direct diagnostic flags.
No bootloader/installer can write the bank in this profile; stage the verified
full S1PK from local inputs with the fixture's new `--split-pack` option.

The 85,380-byte image is split after 68 KiB. The first extent starts at
0xE3000 (the end of slot 2); the remaining bytes sit in the 16 KiB extent at
0xD2000 (the end of slot 1). The footprint including sector rounding is
84 KiB; no app-flash or slot-3 preset bytes. The boot path checks the complete
image CRC across both extents. Factory indices are enabled up to 906 in
the profile; the old contiguous FDATA boot path is not used. The preset
reader takes the compressed stream directly from the two extents.

The existing default BREAK generator emitted slot 1 and slot 2 raw ADPCM
images of 60,237 and 50,061 bytes. They fit the capped 64 and 52 KiB slots
without a new sample codec. Existing larger user slot images would not
necessarily fit. The prototype package has no installation path or validated
sample migration and is not a nightly candidate.

Both native direct profile builds passed code, RAM and register-access
checks. Elite: 1,052 B XIP free. Pro: 1,060 B XIP free. Both: 688 B pool
margin. Actual refill/watchdog behavior of the exact images is a separate
gate. The compile profiles here are for evaluation, not release.

Retain the 906-entry test corpus and no legacy bank. Before publishing,
make the installer advertise and enforce the exact new slot limits, verify
backup/restore and interruption recovery around both extents, then run the
current firmware gate including the independent DMA witness. No firmware,
controller, preset or sample blobs are stored in this checkpoint.
