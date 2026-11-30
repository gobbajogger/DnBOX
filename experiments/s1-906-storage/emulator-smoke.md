# Native emulator storage smoke

On Elite and Pro, the exact 906-entry split layout booted with program
517 (catalog entry 518) and authored Delay, Room and ARP state. In a
second smoke both models enumerated all five original BREAK assets
(zones [3, 2, 0]) while still loading program 517. No emulated flash
erases or writes; the full seed was unchanged. The `stage_five.py` helper
reproduces byte-identical emulator staging with the exact original ADPCM.

These are storage/adoption smoke tests, not loaded audio timing results.
The old runner did not actuate live ARP or start 808 or BREAK render and
only hit ten 909 rows. It lacks the independent DMA witness. Do not claim
zero-dropout qualification or install a package based on these runs.

Re-run with the public eight-tick witness pinned by bb3173f and normal
direct-DMA firmware. Qualify the complete heavy tape and verified
installer delivery separately.
