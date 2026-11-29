# Native realtime continuation: C21

This is an unfinished, reproducible diagnostic source checkpoint from the user-selected c3f6a389 continuation. Apply the complete `candidate.patch` to e2baf84eb5eb51bf4f800fad38974c2785aa16e4. Real-time playback and installation qualification remain pending.

## Current implementation

An 8,192-byte bounded UI command tape retains the original raster fallback and pixel output. Rendering the fallback in six-row bands reduces its complete allocation to 11,072 bytes. Asynchronous DMA reads the inactive tape suffix only while it is owned by the transfer. BREAK checkpoints retain the original exact predictor and index values in separate arrays. Neither change alters project or sample formats.

Recovered SRAM holds closed 808 and Chicago renderers, Synth One setup and utility leaves, exact sine and tanh tables, and selected control dispatch bodies. The application retains the original global delay storage, authored drum tails, six Synth One voices, both complete kits and the full pinned scene. The shared Synth One delay-retime bank is temporary, main-core-only storage; each owner copies the resampled history back into its own arena before rendering or worker publication.

Private drum passes reduce register pressure without changing authoritative state-store order. The 909 engine can accumulate centered dry audio once only after proving its engine-owned disjoint outputs and exact equal stationary pan gains; ordinary API and asymmetric paths retain the original renderer. Sample decoding keeps ordered cursor publication. BREAK and 909 share the existing exact IMA transitions. No second transition table is allocated.

Synth One uses bounded, dynamically validated non-control-tick dry tiles, a live folded-voice dispatch plan, packed stereo compressor results, and delay-coefficient refresh only on the original delay tick. Late admission to the existing folded renderer is a bounded sound approximation: all 695 factory/INIT records were exact in the archived compact test; edited six-note retrigger comparisons were inside the unchanged 1 dB level and 3 dB spectral limits. Candidate serial, worker and forced recovery outputs match. The KR16 and deferred Room experiments are not part of this C21 checkpoint.

Chicago keeps the exact sparse oscillator routes, integer Drive shift, software FMA rounding/alignment and quiet scheduler. Sequencer, runtime and drum control roots plus Chicago's render wrapper are copied into guarded RAM. Cross-range calls load the final linked XIP symbol explicitly. The adjacent audit validates every such indirect control site with both instruction decoders and a conservative all-predecessor register-flow proof. Calls within the copied island remain relative. Unknown targets, cross-island relative transfers and absolute references into the copied island fail the audit.

## Factory data packaging

Set `X0X_FITTAB_RODATA=1` when building. Cold Chicago and Miami preset data now occupy the existing fixed FITTAB sector. The original 1,404-byte FTB1 prefix is unchanged; the added FTR1 header and 2,485-byte payload use 3,909 of 4,096 bytes in total. The builder checks linked payload bytes before packaging, and startup checks the expected length and checksum. A stale or missing tail enters the existing safe mode before engine startup. A raw application replacement with an old FITTAB asset is therefore insufficient; replay or installation must use the matching complete assets. No protected bootloader or calibration sectors were changed.

## Verified limits and playback

| Resource | C21 Elite usage | Capacity |
| --- | ---: | ---: |
| Application flash | 552,456 B | 552,672 B |
| Ordinary RAM | 99,224 B | 99,840 B |
| Protected DSP code | 46,336 B | 51,200 B |
| Pool | 282,384 B | 291,264 B |

The pool retains its 8,192-byte reserve plus 688 bytes. Stack allocations and guard locations are unchanged. Both instruction decoders agreed on 1,615 protected relative control transfers, with 94 explicit XIP target evidence records. The ordered 808 hat, 909 tom and 808 clap publications and the four bounded relative 808 dispatch tables passed their native audits.

The eight-second strict 360 MHz phase-zero scene still **fails**: **13,075 microseconds maximum callback and 59 of 614 failed physical refill edges**. The physical period is 66,846,720 emulator ticks, or 11.605333 ms; the engineering gate remains at most 10,809 microseconds and zero failed refills. Six live ARP keys, Delay and Room, eleven triggered rows of each kit, Chicago, BREAK and the complete authored tails were verified. The exact Elite ELF SHA-256 is `40fade8c7102cdb24232e678be49072228e80eeba1a54aabc5fcc0d11b83bf91`.

| Candidate | Peak callback | Failed physical refill edges |
| --- | ---: | ---: |
| C13 | 13,168 us | 107/613 |
| C16 | 13,161 us | 76/613 |
| C18 | 13,139 us | 68/614 |
| C19 | 12,921 us | 68/614 |
| C20 | 13,334 us | 89/614 |
| C21 | 13,075 us | 59/614 |

C17's lower measured peak was held because a computed internal dispatcher failed the relocation audit; C18 replaced it with direct calls. C20's initial host-killed attempt is excluded. Peak phases and scheduling differ between candidates, so these measurements do not assign a precise gain to any one edit.

## Reproduce

1. Create a clean worktree at e2baf84 and apply `candidate.patch`. Do not layer this complete delta over an older diagnostic patch.
2. Use the toolchain, SDK and pinned controller templates from the parent handoff. Set `X0X_FITTAB_RODATA=1` and run `build-diagnostic.py` from the candidate worktree with model `elite` or `pro`, `continuation/five-settings.json`, and this directory's `flags.txt`.
3. Generate both probe layouts with `../build-layouts.sh CANDIDATE FLAGS OUTPUT`. The shared delay bank changed the private part size from 7,496 to 5,344 bytes; both the target and live-ARP layouts must match the compiled candidate.
4. Run this directory's `audit-prepared.py ELF` with `JIELI_TOOLCHAIN` and `FM1_EMULATOR_DECODER` set, then `audit-808-tables.py ELF OBJDUMP` and `audit-drum-publication.py ELF OBJDUMP`.
5. Stage into a new directory with `fixture/stage.py`. Run `fixture/replay-live-arp.py` with `--layout OUTPUT/target-layout.bin --arp-layout OUTPUT/live-arp-layout.bin --offsets 0 --dma-witness --diagnostic-full-tail`. A complete timing failure exits 1; a killed run or missing footer is invalid evidence.

## Remaining qualification

Further whole-scene improvement is required. A qualifying candidate still needs Pro, sustained playback, other phases and roles, normal load-guard operation and the remaining regression matrix. No device writes were performed. This is not an installable release or a real-time success claim.
