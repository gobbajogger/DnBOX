# Dual #900 Synth One live ARP: keep both owners' note events

These are diagnostic tests, not a firmware optimization or a release pass.
The ordinary grouped Pro replay is still 13.743 ms with 165 firmware XRUNs.
The cutoff remains 10.809 ms; no overload guard or independent DMA failures are allowed.

Add the two read-only observer patches to the observer in the parent checkpoint
and run the same Pro phase-0 8.5-second live-ARP tape with FM1_DNBOX_PAIR_ENTRY.
Compare PCM, DMA edges, final RAM, and virtual NOR against the ordinary run:
all four files matched byte for byte. The hashes of the common outputs are
in identical-output.sha256. The CSV fields after the marker are absolute tick
(2.88 GHz), whole-skip flags for A and B, callback counts for A and B.

217 of 226 spans took a full quiet skip on both owners. For the worst refill
(e463), the 20- and 256-frame spans were quiet, but the 236-frame span did not
take the full skip. Each owner ran six note callbacks in that middle span.
The parent native probe saw one full-length DSP entry per owner in that span.
Do not omit either owner's event processing when reusing an audio result.

Host tests at -O0 and -O2:
- The quiet-only reference accepts 55,408 of 120,000 deterministic windows.
- The extended reference admits events at sample zero on a private sequencer copy
  and only accepts when the remainder is quiet. It compares event order and
  the final ARP state with a per-sample reference. It accepts 61,739 windows,
  including 5,924 with first-sample events, and rejects the other 58,261.
- The typed DSP helper rejects unknown storage and invalid geometry or aliases.
  Its fixture compares and independently publishes post-state, leaving the
  second owner with its own backing and pointer identity.

To reproduce the sequencer tests, compile each preflight C file with the host
compiler at -O0 and -O2, including firmware/src, and link with -lm. The DSP state
test also needs the observed grouped candidate's Synth One feature flags
and include paths. Native target-layout.c uses the grouped candidate's
Pi32 r3 flags. The small object for the typed DSP helpers consumes 684 bytes
before ARP and coordination code (not including the diagnostic layout map).
The measured grouped images had only 140/148 bytes of XIP free on Elite/Pro.
The current helper is not a fit and has not been integrated or timed.

Keep the two ordinary jobs available on rejection. Do not reroute both drum
kits from a speculative sharing test, add a wait, or suppress either lane's
ARP/MIDI, lane FX or mixing. No binaries or installer changes.
