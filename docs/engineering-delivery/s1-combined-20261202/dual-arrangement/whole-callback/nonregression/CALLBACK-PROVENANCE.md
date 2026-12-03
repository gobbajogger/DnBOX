# Callback provenance preflight (synthetic, not native qualification)

Call `validate(timing, paths, expected, failed_edges=set(score["failed_edges"]))`
after the existing independent cadence and DMA scorer have accepted the same
raw DMA/PCM paths, and before comparing counters in the paired comparator.
Use the actual pinned ELF, complete playback fixture manifest (including
staged input identifiers and event tape), and actual emulator executable as
paths "elf", "fixture", and "runner"; other paths are the raw "dma" and "pcm".
Populate expected digests from independently checked receipt/build pins. The
producer's "binding" must carry the same five hashes, plus "arm" containing
the exact raw DMA arm record. Do not create this binding retroactively on
an unbound callback transcript; the separately approved observer must
emit the transcript under that immutable run context.

Each scored callback (one per physical edge, after two priming edges) binds
its edge ID, scheduled_tick, observed_tick, bank, bank_address, irq_ordinal,
open_tick, close_tick, render_us, guard_activations and firmware_xruns. The
physical target is the bank becoming active at that edge, not the outgoing
bank. Callback begins after the prior observed physical edge and before
the current nominal edge; it must begin within 80 us of the prior observed
edge by default. Callback closure may cross the deadline, and must enclose
observed target-bank writes where present. The native timing producer will
have to prove its measured interval maps to the reported firmware duration
or supply separately measured duration fields; this contract must not
fabricate timestamps to force a match. It accepts monotonic IRQ ordinals
and disallows intersecting measured intervals.

Fail closed for an entirely absent callback even when that edge failed DMA.
An independently failed DMA edge with an actual, physically anchored
callback may have zero writes. Do not equate 'no callback' to '0 us'. This is
diagnostic comparator admission, not a requirement that a failing baseline
actually renders every half. Supporting absent callbacks later needs a
separate schema, actual observation proof, and explicit comparison
semantics. This module does not establish warmup guard/XRUN attribution,
producer truth/signatures, per-span sustained voicing, deadline success,
or native two-board evidence; keep those separate checks.

    python3 -B -m unittest -v
