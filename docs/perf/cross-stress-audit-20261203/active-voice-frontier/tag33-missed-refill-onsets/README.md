# Why the shortcut introduces missed refills in one heavy pair

This is diagnosis, not a release. Retain the oscillator change as an opt-in candidate, and repair the newly exposed costs rather than dismissing its measured gain.

The same tag33 Pro ELF, package, virtual NOR seed, input tape, physical DMA epoch, and 360 MHz strict runner were held fixed. The passive stage probe reproduced each previously scored mode's full PCM, RAM and independent DMA trace byte-for-byte; NOR copies remained byte-identical. The probe records guest callback ordinal, current worker mask, section length, stage publications and converter entries. Core 1 elapsed-in-slice charge is not wall time. No hardware or release binary was changed.

- Ten of the 20 new failing physical edges are primary incomplete writes: 410, 426, 446, 618, 625, 627, 637, 639, 641, 643. All are 2,048/4,096 bytes except 618 (2,180); no trace gaps or geometry faults.
- Ten (425, 427, 615, 619, 626, 628, 638, 640, 642, 644) are stale continuations. No new callback opened in the target lease while the previous producer finished late, and the same-bank audible fingerprint stayed stale. These are not ten independent compute problems.
- All ten primary onsets retain actual worker mask 0x0a and guard count 1 in both modes. Eight change the ordered subdivision at the same physical edge. Different callback ordinals mean these are not the same logical music frame; even the two unchanged shapes (446/639) cannot yet be called same-work regressions.
- At 410 the shortcut emits the first 256 frames 194 µs earlier. Fallback's second 256-frame block is a single span. Shortcut's second block is 104+152 frames, with its final Bass B publication 469 µs later than fallback even though its final publication-to-converter tail is 116 µs shorter. Second output starts 105 µs after the real flip. This is not simply slower oscillator math or a lane-assignment change. An actual event boundary must not be moved or skipped.
- At the final primary publication, 9 of 10 have Bass B ready before the flip. Event/mix/FX/master/output work still remains; the shortcut's final Bass B publication-to-converter time is 166–588 µs. The last one (edge 643, B publication already 79 µs late) needs savings upstream as well. Edge 618 starts converting about 1.1 µs before the flip and publishes only 132 bytes of its second block.

## Active clean sound proof

Separate same-image, same-preset/control test with one held note per lane and note-off/retrigger (same project/FX and the drums/BREAKs retained): both modes have **zero independent failures / 669 refills**, zero firmware XRUNs and zero guard, and full PCM is byte-for-byte identical. The first shortcut site was exercised at least 122,880 times in observer mode; unlike the #827+Chicago boundary control, this one exercises the changed path. Peak is 10.072 ms fallback vs 9.996 ms shortcut. No qualification of six voices per lane, Elite, or all effects/preset combinations implied.

## Next experiment

Maintain separate ledgers for physical leases and matching logical frames (sequencer sample cursor, consumed MIDI/command queue, actual per-span events, render lengths and worker placement). The same-physical-edge onset list is not itself a same-work comparator. Reduce exact span-boundary work or ordered FX/master tail while keeping all events at their real sample positions. Verify both mechanisms, include the upstream-only 643 case and unchanged-geometry controls, then cross-check long stress and unlike preset order. Do not use guard, new buffering, moved events or an enlarged deadline to hide misses.

The original same-image receipt, emulator branch patch, guard conditions and replay wrapper are in the adjacent tag33-same-image directory. The stage probe only reads guest-state words and includes the source patch; JSON and receipt digests are retained here.
