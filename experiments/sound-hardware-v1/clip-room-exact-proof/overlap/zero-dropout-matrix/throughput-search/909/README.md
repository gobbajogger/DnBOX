# Whole kit bus and hot-data 909 trials

Both variants are separate patches against the pinned full-cycle-sine e00f689 Pro proof composition. Use the same stock clock 360 MHz, digest-pinned strict emulator, both sequenced kits and six held Synth One notes. Neither changes scheduler, drums' parameter state, preset, engine selection, replay seed, MIDI, reserves or qualification.

* **Unity dry pans.** Final RAM on the known baseline held-note snapshot shows all 11 voice pans have both settled coefficients exactly 1 and both deltas zero. Only clap reverb send is nonzero (0.39370078); all delay sends are zero. These observations motivate but do not turn into assumptions: the code dispatches only for two exact unity gains with no glide. It carries out dry-left then dry-right additions in original sample order and leaves sends and fallback (including mono/solo) unchanged. Multiplying a finite binary32 value by exactly one does not change it.
* **Hot-data probe.** Copy 1,026 unchanged binary32 tanh LUT values from XIP to a 32-byte-aligned audio pool replica at drum init. Route only the hot 909 inline, circuit and cymbal reads to the replica; shared generic lookup and exported table stay on XIP. The observed footprint includes section alignment overhead. No modification to interpolation coordinates, cells, shape gains or arithmetic order. This is a placement proposal, not a diode table/layout or codec approximation.

Both host tests independently match 24,358 mixed-control/spans and 3,135,332 frames, all four buses and the complete 7,648-byte mutable kit state (project immutable pointers), at -O0 and -O2. Native strict replay is the adoption criterion, not host arithmetic equality.

| Candidate | Mixed peak | Stale spans | Completed halves | Free XIP | Raw free pool |
|---|---:|---:|---:|---:|---:|
| pinned full-sine | 15,430 µs | 49 | 341 | 4,372 B | 35,584 B |
| unity dry pans | 15,797 µs | 49 | 340 | 4,324 B | 35,584 B |
| hot data | 15,843 µs | 49 | 340 | 4,308 B | 31,480 B |

Both regress the actual gate; neither is retained. The boot-hot variant's actual RAM was checked byte-for-byte against the linked XIP LUT, all 4,104 bytes exact. No claim on which layout or processor effects caused the timing changes; these are native measured full-build results, not disassembly estimates.

The additional instruction-placement row will move only the 909 bus/emit leaf kernels into existing copied executable RAM. Attempts to include d9_warm were ruled out in the direct section-placement form: PI32v2 R_PI32V2_LONG_JUMP_23M2 could not reach both d9_biquad_reset then d9_biquad_tick in XIP from RAM. The tested leaf-only patch does not rewrite those callers or arithmetic. An ordinary no-call leaf move with absolute-address indirect call targets should be analyzed separately from any future far-call bridge (the move itself is not permission to execute audio code during flashing).

The final linked RAM-leaf variant with immutable indirect call pointers was 15,815 µs / 49 stale / 340 completed, 4,404 B XIP free and 35,584 B raw pool. The RAM code bodies (136 + 238 B) matched the ELF in the native boot RAM dump and end of copied code was 0x01c01294 (<0x01c01800 controller boundary). Host bitwise 24,358 blocks / 3,135,332 frames at -O0/-O2. Reject this variant too. Do not conflate this with an architectural determination that every SRAM layout would be slower: these changes are blinded to instruction-cache phase differences and include the cost of the necessary indirect calls.
