# Shifted-onset guard-free oracle diagnostic

Separate Pro test, same exact ELF and fixture as the phase-zero test except all twelve held MIDI inputs are shifted +75 ms. The emulator changes exact held #827 only; transfer and comparison are still uncharged. The diagnostic window is 4.45–6.2 s over a 6.25 s shot.

- Matched real pair on the experimental route: 199/199 identical individual leaf pre/post states and raw PCM. Up to 1,960 changed canonical bytes per span. 14.637 ms whole-shot peak, 75 XRUNs, 150/475 DMA failures overall, 147/150 in-window, guard applied in the window.
- Ideal B replay: 388 leaf substitutions, 9.385 ms peak over 149 fully-contained firmware refill-counter writes, 0/150 in-window failed DMA and no guard application, activation or XRUN there. Whole shot 11.992 ms, 2 XRUNs, 4/475 failed (first 474), and one guard after the window ended. Both bank schedules have one arm, 477 emitted stereo halves, and exact 33,423,360-tick cadence.
- Replay PCM SHA-256 b7111d752076960249dde351351ae1bce1af5ca4d9211be7fddfa2144b7d2ba0. Replay DMA SHA-256 2c5be78b0483bce03f6496fdb89ed50845a3c3879f92d6a9818219f7b18d032b. No claim of whole-arrangement sound parity or native transfer economics.

Still needed: original onset without guard changes, full shot, both models, clean audio/state reference, actual target-software transfer/ACK costs, and unlike/ARP controls.
