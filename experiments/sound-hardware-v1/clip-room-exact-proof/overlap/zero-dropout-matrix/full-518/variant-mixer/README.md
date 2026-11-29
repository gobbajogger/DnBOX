# Settled dual-kit mixer scan fusion

Reject. Same Pro at 360 MHz, six actual held Synth One notes, real sequencer transport (60 or 61 MIDI clocks), unchanged both-kit fixture/controller/seed/emulator digests. Source: pinned e00 plus e41a5c4e joined source (numbered release-shaped patches + prefix + 909 sampler + modulated LFO worker). Control package SHA256 18ea8cb23d7471ce6235f88b80f6e03bc2d62558c82917272231a5aeca6a3d18 and seed SHA256 8b55d3944fe61f21f006a779c3eb6f748616a980e29f97bb3ecb72091dcb221e reproduced exactly before replay. No flash writes or physical installation.

Same fixed gain per-bus arithmetic and original 909→808 addition order; when all six relevant glides are settled, fuse four gain sweeps, stereo-to-mono center, kit sends and meter into one scan. Still produce both raw intermediate scratch buffers. Moving glides and short (<32) spans remain on the old path. Host at -O0/-O2 passed 10,000 dual-kit spans, 1,293,456 frames, all four buses, meter and intermediary scratch values unchanged including signed zeros. Use check-fused.py to extract exact tested function bodies from engine-control.c and patched tree; compile check-fused.c -ffp-contract=off -fno-fast-math.

| e41 control vs one-scan candidate | Peak µs | Completed | Stale / late |
|---|---:|---:|---:|
| Dry control | 15,825 | 348/391 | 41/42 |
| Dry settled | 15,961 | 345/391 | 44/45 |
| Authored wet control | 18,192 | 345/391 | 40/41 |
| Authored wet settled | 18,594 | 344/391 | 41/42 |

Wet RAM confirms factory 607, actual Delay and Room taps nonzero, and six gates. Candidate dry has 7 pre +37 post-note stale spans; wet has 4 pre +37 post-note. Native flash costs 608 B (1,524 B free), no RAM or pool delta (27,464 B beyond reserve). Reject both: this was not a slowdown from enabling additional sound stages or hitting memory.

Attribution from e41 trace: wet waiting in core0 B-ready loops 2,182.29 µs, platform joins 0.84 µs; core1 9,529.05 µs elapsed drum stages plus 5,204.67 µs upper DSP body time. Approx. 13,086 µs core0 prefix and B elapsed accounting after subtracting explicit spin, but this is not demultiplexed exclusive useful time. Even subtracting all recorded spin only reaches 16,157 µs for that traced worst half, above the 10,809 µs goal, and cannot be treated as bound on other future designs. Dry also has only ~1.045 ms of measured ready spin.

An independent intrusive long PC profile of the later uninstrumented reference changes guest cadence (14 versus 40 stale), so do not infer deadline satisfaction or a work-rate lower bound. PC weights localize core0 to S1 render, voice and compressor (23.09+9.10+6.76+6.02 percent, disjoint function intervals, not entire guest time labels) and core1 to the renderer for the 909 (28.79%), 808 cymbals (11.86%) and oscillator bank (6.11%). Core1 explicit add/scale glides + meter are about 1.97% of this altered slice. Unmapped high XIP addresses are not attributed to a specific task without controller symbols. These priorities suggest actual hot DSP/algorithm reduction rather than more bus traversal sweeps.
