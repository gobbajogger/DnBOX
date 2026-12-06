# Synth One: scan Exp-Golomb prefixes a byte at a time

Compared against `90ab0ec1a785bd2936838ad5ac00e29f322e0228`, the existing byte-chunk decoder. Uses the PI32v2 native leading-zero instruction on already fetched bits. No change to pack format, preset data, audio quality, guard, latency, or clock settings. The overflow cutoff still consumes exactly the first 32 zero bits without advancing beyond them.

Both exact sealed candidate images used the same LLVM 23.1.6-2, AC79 SDK 1.2.14 and connected native Bluetooth setup. In the matched five-key release-tail switch (Bass A: JEC Atmostrings 2 #279 → JEC String Machine 2 #283; Miami silent in Bass B), Pro and Elite both improved **10.795 → 7.532 ms** on the same logical half (384). All four arms had no audio DMA misses, no firmware late increment through the switch, and zero recorded guard activations during the run. The actual captured output was bit-identical across 118,784 stereo frames in each comparison; SMC stayed connected. This is 3.277 ms below the 10.809 ms bar for this observed switch, not a held-note or physical clock qualification.

Host proof: existing scan fails the directed bound (32 byte reads vs maximum 9); replacement matched 41,984 prefix/cursor cases, all 906 names and all 130,464 ordered parameter writes in split and contiguous views. Instrumented #283 byte reads 88,968 → 62,619. Native standalone object uses CLZ and has no external helpers. Both app images fit their private exact release overlays and resealed with unchanged protected-SRAM geometry.

Timing receipt SHA-256 `7de603c6ba30f5efb382b179782adbcc04d8f282342b0f19daa408ded01ecbec`; matching PCM and direct guard receipt `476dfdcf57107e22532b3a329281bc298f9691d013b36a6e73b24d43e02466f7`.

This is a draft working-baseline update. Bass B for this second candidate, full firmware acceptance, hardware operation and Nightly remain unverified/unpublished.
