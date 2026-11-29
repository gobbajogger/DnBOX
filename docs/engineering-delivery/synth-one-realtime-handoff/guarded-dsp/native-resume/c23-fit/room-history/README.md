# C23 committed Room history experiment

Opt-in diagnosis only. Do not change the default C23 fit profile. The existing
DNBOX_DIAG_S1_ROOM_COMMITTED option uses the ordinary Room tap time, gain and
block-floating history. It omits the staged-history lookup only when the
fixed tap can never read the block being written. The original reader stays
available. Changes to feedback, the other effects, clock, buffer geometry,
and memory reservations are not part of this experiment.

Reconstruct the headroom baseline via the parent c23-fit recipe. For the
experiment make a copy of c23-fit/flags.txt and append one line:

    -DDNBOX_DIAG_S1_ROOM_COMMITTED=1

Build the two arms separately with the same settings, firmware source, toolchain,
controller, and playback fixture. Use the corresponding native layout and
all three assets. Run for 24 seconds at offset zero and 8 seconds at +2 ms;
check phase and duration separately. Vendor code shows the admitted case
jumps past the original staged-history checks, with a mode branch per tap.
The app image is 80 bytes smaller on Pro and uses the same RAM and pool.

From the reconstructed firmware root, run the direct test with the path to
the test file in this directory:

    cc -std=c11 -O2 -fno-fast-math -ffp-contract=off \
      -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_ROOM_COMMITTED=1 \
      -Ifirmware/src -fsanitize=address,undefined /path/to/room-history-test.c \
      -lm -o /tmp/c23-room-history-test
    ASAN_OPTIONS=detect_leaks=0 /tmp/c23-room-history-test

It compares the complete Room output, normalized filter state, and block-float
arena over 1,620,000 ticks including feedback changes and wrap. The stock
44.1 kHz geometry admits the shortcut; at 48 kHz the conservative guard
uses the ordinary reader. The test injects a short in-range tap to verify
that actual staged reads still work. A separate host serial whole-part run
also matched 10,927,124 bytes of PCM and state. These are bit-exact host
results, not native audio or independent DMA qualification.

## Fallback full-wet replay

Stock 360 MHz, six held Synth One ARP notes with Room and Delay, both full
kits, Chicago, BREAK and authored tails. Scores are firmware underruns,
not independent physical refill failures. Both Pro pairs verified full load,
unchanged NOR, and zero skipped cycles.

| Board and replay | C23 fit baseline | Committed history | Delta |
| --- | ---: | ---: | ---: |
| Pro, 24 s, phase zero | 13.201 ms / 216 | 12.967 ms / 187 | -234 us / -29 |
| Pro, 8 s, +2 ms | 12.567 ms / 15 | 12.990 ms / 12 | +423 us / -3 |
| Elite, 8 s, phase zero | 12.710 ms / 16 | 12.488 ms / 12 | -222 us / -4 |

The sustained phase-zero Pro result improves both measurements, but a shifted
short replay has a worse peak. This is not a release choice. Further coverage on both
models and under normal load protection is required before any installer use.
Stock qualification remains at most 10.809 ms and zero failed refills.
