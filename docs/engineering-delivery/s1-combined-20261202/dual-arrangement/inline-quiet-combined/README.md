# Inlined oscillator pair and quiet interval: make it fit without moving limits

This is a diagnostic on the attack+square base. It combines
`-DDNBOX_DIAG_S1_INLINE_OSC_PAIR=1` with
`-DDNBOX_DIAG_S1_KR_QUIET_PAIR=1`, placing only the control-interval
quiet proof helper in XIP through the existing absolute call entry.
Nothing in the actual audio loop is moved to XIP. The unchanged
link layout fits on Elite and Pro: 172/180 B XIP free, 51,040 B
permanent code, 688 B above the pool reserve, zero added queue.
The independently decoded branch audit passes with 6,964 transfers.
Run with the original direct settings; use the parent oscillator-call
path layout checker for its inlined-symbol expectation.

All 906 host presets and 13 warm, directed live-edit programs are
bitwise exact where measured (PCM, voice state, RNG, LFO). Exact 8.5 s
full-load phase-zero native results, Elite/Pro respectively:

- #657 + #900, 12 held voices: 13.037/13.040 ms, 175 XRUNs,
  349 bad independent refills and one guard each.
- #867 + #900, 12 held voices: 13.061/13.231 ms,
  172/174 XRUNs, 343/347 bad independent refills and one guard.
  Pro is worse than single-flag inlining (12.978 ms), so do not
  call this the best candidate for every workload.
- #657 + Chicago: **10.695/10.722 ms** and 0/671 bad refills
  on each board. A guard still activates on both; **not a pass**.
- #900 + Chicago: 10.371/10.377 ms, zero guard, XRUN, or missed
  refills (671 scored each), identical PCM across models and
  to the unguarded inline-only Elite control.

Each run verifies the programmed patch layout, holds/load, both
full drum kits and BREAK with five loops; no virtual NOR writes.
Changed guarded render timing may affect DAC and is not general
native parity. No defaults, Nightly, or hardware changes. Continue
after the measured 12-voice failures, not just the improved mixed rows.
