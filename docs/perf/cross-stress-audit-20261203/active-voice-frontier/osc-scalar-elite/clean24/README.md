# Elite 24-second clean scalar result: timing passes, PCM fails

Canonical outlined-linear reverb versus the exact scalar-only change, Elite #827 + Chicago, six actual held Synth One roots at phase +5 ms, both kits, BREAKs, same source project and intended MIDI tape, matching relative DMA cadence, and unchanged virtual NOR.

Both runs had zero firmware XRUNs, guard activations and independent DMA failures out of 2,007. Peak 10.126→10.073 ms. **Do not enable the scalar change based on these results.** The actual full 4,114,432-byte scalar PCM stream does not match the canonical reference (first differing byte 659,732, stereo frame 164,933; first differing active fingerprint sequence 322). The comparator directly reads actual emulator bytes; both lengths and complete hashes are saved. It avoids retaining redundant PCM without weakening the zero-dropout/bit-exact check.

Actual ordered USB words agree, but the second observed sender timestamp is 4,408 ms in the reference and 4,409 ms in the scalar run. That is not by itself proof of a different sequencer sample or of DSP divergence. Follow-up: reproduce the same early mismatch with a short aligned waveform window and then compare actual guest receive/consume positions. No hardware, release or default changes.
