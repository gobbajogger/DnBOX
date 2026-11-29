# Passive wet-state witness for the full arrangement

The prior replay's `load_verified` verifies the preset and wet targets,
not the live effect buffers. This optional, offline check reads the
actual effects from the emulator RAM dump and its exact matching ELF.
The companion layout is built by the vendor compiler, not linked
into either firmware. It does not add work to the playback callback.

Rebuilt both Pro arms of the 24 s early-BREAK versus ring/Room/Chicago
comparison because the original temporary RAM files weren't available.
The strict 360 MHz timing reproduced exactly (15,434 µs/799 firmware
XRUNs and 15,018 µs/767 respectively). Neither passes. No change to the
program, timing budget, device, or release configuration.

Both snapshots have the same active compact FX geometry:

| Field | Early BREAK | Combined |
|---|---:|---:|
| Delay pool available / allocated to live lines | 2,152 / 2,144 B | same |
| Delay time, current / target | 666.477 / 666.667 ms | same |
| Delay history write stride | 84 audio frames | same |
| Long / short ring lengths | 704 / 368 words | same |
| Long / short effective coverage | 59,052 / 30,828 audio frames | same |
| Room line lengths | 321, 380, 437, 503 | same |
| Room network update interval | 2 audio frames | same |

The long and short rings both have nonzero history at every live address,
and both pass `dly_fits` for current and target taps. No buffer alias or
history outside its bank. All four Room lines were populated, with nonzero
wet return in both channels. The negative controls reject a bypassed
delay, an uncovered live tap with unchanged targets/capacity, a wrong
bank pointer, and a dry Room snapshot.

This rules out a disabled effect or different delay geometry **at these
stops** as an explanation for the timing difference. These are not aligned
sample boundaries, not proof of unchanged native PCM or state, and not
independent DMA coverage. The 84-frame stride is 525 Hz for the compact
delay's internal history, not the sample rate of firmware playback. It
is **not** a full-rate original-app delay accuracy claim. Reuse the audio
A/B and add matched logical pre-DMA waveform/state comparisons for
candidate promotion.

## Run on a verified snapshot

Use the existing heavy replay and exact ELF, with the original
`replay-live-arp.py` report and `shift0/ram.bin` retained.

    JIELI_TOOLCHAIN=/path/to/toolchain sh build-wet-layout.sh SOURCE FLAGS out-layout.bin
    python3 wet-state.py out-layout.bin EXACT.elf REPLAY_DIR
    python3 test-wet-state.py out-layout.bin EXACT.elf REPLAY_DIR

Use the flags from the build used to make the snapshot. The compiled map
in the ELF identifies the current (smoothed) control slots. The reader
checks the layout against the native owner symbol and ELF digest, validates
both delay banks and Room storage, and saves cursor and history details as
well as capacity. The two receipt JSON files contain hashes and derived
observations, not raw RAM.
