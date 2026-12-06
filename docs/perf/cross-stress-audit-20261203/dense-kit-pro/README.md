# Dense percussion stress, first Pro fixture

Diagnostic on the exact same Pro #656/#627 native image, seed, runner,
phase-zero held notes and project as the earlier 8.5 s controls. Overlay
adds two real MIDI kit bursts at guest 4720 and 6600 ms, nominal velocities
64/127 and OH–CH–OH. This exercises velocity, not the separate sequencer
accent bit. #627's own delay remains off. The pinned native compiler
reported all three aggregate sizes matching the exact ELF.

All 11 hit timestamps in each kit changed around both bursts. In one
physical DMA window per burst, snapshots show 11 909 paths (mute
countdowns for synthesized voices, playing flags for samplers), 11
selected 808 active lanes, both lanes of six stage-1 synth roots, and one
active BREAK voice advancing its cursor. This is stronger than lifetime
totals; not proof of sample-level simultaneous audible hats, every
voice's PCM, exact choke fades, or all five BREAK IDs. Cursor proof is for
the stock fixture only. State/position snapshots share a physical window,
but do not establish which samples reached the DAC in a failed refill.
The USB sender log went to stdout; the retained filtered stage capture
does not independently count all 60 commands.

Independent result: 15.079 ms peak, 176 XRUNs, 352 of 669 failed edges,
one guard. Without the overlay a retained run on this board/image/phase
measured ~13.788 ms with the same aggregate XRUN/refill counts. This is
a stress delta, not a timing attribution or an optimization. The new
peak is 4.270 ms above the release bar. No qualification or release.
