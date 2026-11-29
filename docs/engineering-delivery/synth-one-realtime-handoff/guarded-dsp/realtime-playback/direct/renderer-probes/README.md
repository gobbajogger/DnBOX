# Direct playback: exact Synth One Room and oscillator probes

This patch is opt-in. It does not replace the normal-guard baseline, add an
audio queue, change output latency, or qualify a product build. Start from
the [direct fixture](../README.md), with unchanged 360 MHz, 44.1 kHz and
512-frame DMA. All variants preserve the existing DSP arithmetic and fix no
input on the basis of a particular preset.

## What the critical callback did

An independent service trace on the full-tail baseline used a separate
8-second shot. Audio matched the 24-second baseline prefix byte for byte.
At the first missed physical deadline (around 6.031 s), each long Synth One
span entered its Room/output finish at 6,023.754 or 6,029.189 ms. The peer
published Chicago at 6,024.933 and 6,029.847 ms, respectively. In the first
span the peer stayed busy until after Synth One mixed; in the second it
released the Chicago work only near the end of Room. Simply moving the whole
Room pass after the existing peer work cannot recover a full millisecond.
An actual overlap would need a different, ordered tile pipeline with its
own private state and rollback, and data to justify it.

A separate passive trace of the same callback matched the baseline audio
prefix as well. The 119 Timer5 interrupts occupied 370.6 µs from ISR entry to
RTI during the 11,824.6 µs audio IRQ. They cannot explain the whole gap.

## Compare candidates

Apply `opt-in-room-and-sine.patch` in a clean continuation checkout. Use
`size-settings.json` and no-queue flags from the parent README. Enable only
the flag(s) below, and re-run the two-decoder direct layout audit before
booting any native image. Normal guard runs keep the original guard on.
A full-tail diagnostic adds `-DX0X_DIAG_DISABLE_LOAD_GUARD=1` and scores
with `--diagnostic-full-tail`; it cannot be a release pass.

- `-DDNBOX_DIAG_S1_ROOM_HP_INLINE=1`: run the same two-state filter inline
  rather than through a five-argument indirect call. The float recurrence,
  coefficient order and signed operations are unchanged.
- `-DDNBOX_DIAG_S1_ROOM_COMP_INLINE=1`: inline the two packed stereo
  compressor detector and gain recurrences on non-refresh frames; use the
  exact existing refresh helper on every original refresh tick.
- `-DDNBOX_DIAG_S1_SINE_DELTA=1`: cache the existing binary32 interpolation
  subtractions in 1,024 bytes after the global delay ring. Do not use it with
  the extra audio queue. The original table, interpolation and FOH math are
  unchanged. The lookup uses no sample assets and changes no quality setting. This diagnostic also
  gives the front-panel setter a stable link section because enabling it
  renumbers an otherwise missing LTO target.

`host-room-ab.sh BASE_S1C DIRECT_FLAGS NATIVE_GEN FLAGS...` compares the
baseline and optional Room variant, at the same state addresses, through
5,440 whole part renders, including release, short spans, pan, stereo Room
and retimed Delay. Compare both outputs and the whole state and shared arena.
The HP-only, compressor-only and combined variants each passed 352,640
stereo frames and state comparisons; a wrong high-pass coefficient sign
was detected. The oscillator standalone test compares 4,194,304 Q32 phases
and all 256 slope words:

```sh
cc -O2 -ffp-contract=off -DDNBOX_DIAG_PREPARED_LEAVES=1 \
  -DDNBOX_DIAG_S1_SINE_RAM=1 -DDNBOX_DIAG_S1_SINE_DELTA=1 \
  -Ifirmware/src/dsp/s1c sine-exact.c firmware/src/dsp/s1c/s1u.c \
  -lm -o /tmp/dnbox-sine-exact
/tmp/dnbox-sine-exact
```

## Sustained Pro, phase zero

Each row scored 1,994 banks over 24 seconds. Use the same load mode when
comparing rows; activating the guard changes the sustained work.

| Candidate | Normal guard peak / failures | Full tails peak / failures |
| --- | ---: | ---: |
| Direct size baseline | 12.409 ms / 93 | 12.668 ms / 178 |
| Inline Room high-pass | 12.588 ms / 88 | 12.557 ms / 128 |
| Inline Room compressor advance | not measured | 12.620 ms / 132 |
| HP + compressor advance | 12.545 ms / 62 | 12.536 ms / 112 |
| Cached oscillator sine delta | not measured | 12.668 ms / 144 |

The combined result cut full-tail failures by 66 and reduced peak by 132 µs,
but with the normal guard the Pro peak **regressed by 136 µs** even as 31 fewer
banks failed. The guard still activated. The matched eight-second normal
Elite shot went from 11.874 ms / 6 of 615 to 11.684 ms / 4 of 615, also with
one guard event. Free app flash in the combined normal images: 1,156 B Pro
and 1,148 B Elite. Pool margin stays 688 B. Comparing all flags disabled
reproduced the baseline Pro app binary exactly. [Sanitized per-run
receipts](measurements.json).

Keep these as opt-in experiments. The retained default is unchanged;
neither model passes zero failed banks, zero guard activity or the 10.809 ms
ceiling. The remaining gap needs a larger renderer change and verification
under both normal and full-tail loads.
