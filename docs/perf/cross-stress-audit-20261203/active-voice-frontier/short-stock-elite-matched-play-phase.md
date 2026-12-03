# Elite short-stock timed LCD diagnostic with a shared Play phase

Both images received identical revised physical keys (Play requested at 3546 ms rather than the original 3550; release remained 3600) and the same fixed-frame MIDI notes, project, wet six-voice #656 + Chicago + both kits + BREAK setup, and charged LCD/UI sequence. A passive observer saw both `req_start` publications before the same render callback and applied `playing=1` in that callback (guest half counter 246), each subsequently emitting USB Play at 3559 ms. Both accepted six of six fixed-frame notes and reported zero virtual NOR erases/programs; NOR bytes verified against both staged seeds.

- Complete native PCM **bit-identical** to each other and to the reference Pro control, SHA-256 `69ab4e62c5c551dc27f84d49d98296937b1fec9d90d1c0384850dde3e04fb7a8`. No active/retired fingerprint divergence throughout either trace.
- **0 / 671** independent DMA failures, **0 XRUN** and **0 overload guard** on each Elite build. Peak **10.205→10.225 ms**; charged LCD wire aggregate **917→909 ms**. This is a six-voice control, not evidence of reduced audio load.
- Original 3550 ms physical-key tape still produced different Play times and audio, with pre-Synth One divergence, and remains marked diagnostic red. The new shared earlier request discriminates phase-correlated divergence; it does not make the original tape or every timing variant equivalent.
- Preserve default 8 KiB, no Nightly, no hardware action; unqualified on the worst unlike/live ARP release cases.

Physical-key tape receipts:
```text
8d19c77dd4a657e981c63ad51cf4b01bfaa0336145129e5b183a8e22aa696ae8
8d19c77dd4a657e981c63ad51cf4b01bfaa0336145129e5b183a8e22aa696ae8
```
