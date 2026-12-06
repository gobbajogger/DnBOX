# Longer phase-offset controls and candidate coverage

Same native held-attack-profile source and fixture pins as the parent
experiment. Phase +5 ms shifts the transport and note tape together.
This deliberately checks a distinct heavy case rather than extending
the phase-zero run and counting it as equivalent.

The 16-frame exact Room tile on #900 + Chicago retains bit-identical
native DAC PCM to the same-board reference over 24 seconds on both
models. Both cases have zero independent failed edges, zero XRUNs and
zero guard; peak 10.657 → 10.611 ms Elite and 10.654 → 10.607 ms Pro.
This is a control, not qualification of a combined candidate.

The tighter attack proof left #627 after 24 seconds with Pro max
11.415 ms, one guard, zero firmware XRUNs and zero failed DMA edges.
The safe attack change alone is not sufficient to get under 10.809 ms
and remove overload handling.

Elite completes the matched long #627 test at **11.406 ms**, Pro at
11.415 ms. Both record **0/2,007 failed independent DMA edges and zero
firmware XRUNs**, while each still has one guard activation. Their DAC
captures match each other bit for bit. The intended native workload
and NOR stability were verified in both. The longer #627 test is now
two explicit manifest rows, bringing the complete known checklist
to 146. No prior case was removed.

On the tighter-attack candidate the phase-zero six-note #657 + Chicago
controls peak at 10.974/10.983 ms Elite/Pro, down from 11.334/11.367
on the immediately preceding held-attack image. Both still trip guard,
zero DMA misses or XRUNs. #893 on Pro reaches 11.153 ms (was 11.373),
also still guarded. The clean #900 short controls remain guard-free
with no missed refill and match the prior #900 PCM on each board.
These are isolated heavy cases, not a pass for the dual-engine test.
