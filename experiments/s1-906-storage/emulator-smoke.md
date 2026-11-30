# First seeded native replay: bank loads, heavy scene not proven

The strict 360 MHz runs on the retained ba83317a runner showed both models
booting the two-extent image and restoring program 517 (catalog entry 518,
Done that) with Delay, Room and ARP configuration intact. Both NOR seeds
were byte-identical afterward, with zero emulated erases or programs.

Neither run qualifies timing. The eight-second tape did not actuate live
ARP, did not start an 808 or BREAK render, and hit only ten of eleven 909
rows. The older runner has no independent DMA witness and produced only
351 DAC halves, well below the fully loaded deskcheck's expected coverage.
The observed no-xrun counters and 6.380/6.384 ms peaks are not performance
results for a loaded project; do not promote based on them.

Next: reproduce on the public runner pinned by the direct-DMA checkpoint,
verify exact workload and full coverage, and retest the now-smaller
BREAK slot map through the installer before releasing firmware.
