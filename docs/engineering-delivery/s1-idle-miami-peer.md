# Idle Miami / active Synth One peer replay

This is an opt-in experimental scheduler path, not a release default. The quiet
lane still owns its state update and its ordered mix; it does not occupy C1's
outer job slot when a stable standalone Synth One can use the existing split
worker. Non-matching spans retain their original plan.

## Measured scope

- SMK-37 Pro and Elite, live keybed, Atmostrings 2 (factory preset 279),
  five held notes, Synth One in Bass A, idle Miami in Bass B, stock clock,
  native Bluetooth with one active SMC link, PI32v2 LLVM 23.1.6-2.
- Same-image negative arm restores the exact original mask only at the tested
  decision. Both boards: 76 decisions inhibited, zero observed voice worker
  entries vs 66 with the route, 26 aligned timing refills and 13,312
  bit-identical stereo frames per board. Pro median 3.937 to 3.067 ms;
  Elite 3.937 to 3.067 ms. Zero independent missed refills, XRUNs and guard
  activations in the short scored window; 42 SMC event pairs per arm.
- Bass B mirror never selected the alternate route; its timing remained flat,
  around 3.877 ms median. No full arrangement, preset-bank or physical claim.
- The different-link-timing bytes in the same-image pair were only the SMC
  beat indicator, which is encoded as MIDI note 0x5D by smc_frame_peer.
  Of 15 ATT writes per board, the indicator-on update moved by one 11.25 ms
  link interval (254 to 255); indicator-off remained in event 274 with a
  different encoded timestamp. There was no delayed musical note in this test.
- Cross-image audio was unequal before the route ever ran, so these captures
  are not used as the parity reference. Keep this opt-in until layout parity
  and broader active workloads can be proven.

Host route-policy check:
`cc -std=c11 -O2 -Wall -Wextra -Werror tests/s1_idle_peer_route_test.c -o /tmp/s1-peer-test && /tmp/s1-peer-test`
