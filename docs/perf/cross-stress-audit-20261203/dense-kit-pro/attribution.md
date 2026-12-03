# Attribute the actual fully loaded 15.079 ms refill

Verified the exact Pro ELF and repeated the same dense tape first with
callback/first-word address markers and then with passive opcode charging.
For both replays, PCM, independent DMA, terminal RAM, and immutable NOR
compare byte-for-byte to the original. Console from the marker repeat
also verifies the 60 host send records. This does not equate host sends
to synth onset or every instrument's emitted samples.

The maximum is an observed 512-frame callback (stretches 256/164/92), not
an inference from a DMA ordinal or instantaneous kit flags. It opens
0.161 us after observed edge 509, writes bank 0 (first word observed),
targets independent edge 510, and closes 3.475 ms after that hardware
deadline in the emulator. Both lanes remain six held at every stretch
start; both kits' active states are independently witnessed in this
callback. The earlier burst is mapped to actual target edge 348.
Generated PCM is not a correct-output reference for those failed edges.

## Leaving the current arithmetic unchanged cannot pass by retiming alone

For the same fixed selected-DSP whitelist in both windows:

- Dense edge 510 charges 10.845 ms on core 0 and 12.163 ms on core 1.
  Even perfect packing is 11.504 ms, 0.695 ms over 10.809 ms before
  excluded work, synchronization and legal ownership constraints.
- Thinner edge 484 charges 10.135 / 11.630 ms (10.883 ms ideal).
  These are exact observed instruction charges in the strict model, not
  hardware timings or a bound for an entirely different DSP algorithm.
- Generic Synth One itself changes by only -0.705/+1.051 us across these
  two different callback fixtures. Core 0's identified 909 tom paths
  increase 0.688 ms; core 1's selected 808 tom and rim increase ~0.409 ms
  together. The exact workloads and subspan geometries differ, so
  attribution by symbol is not a matched one-switch causal delta.

This gives two independent sound-preserving leads absent from the
inactive/meter audit: substantial active 909 tom cost and the 808 tom/rim
repeated arithmetic. Audit cost below those symbols; they are not all
removable. Keep broad common Synth One work in scope: solving only heavy
percussion would not pass the thinner unlike hard synth case. No limit
change, fewer voices, tail trim, DSP shortcut, qualification or release.
