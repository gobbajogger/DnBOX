# Wider stress coverage and a measured drum handoff bound

## Preset coverage

The complete structural screen reads the exact 906-entry factory pack
and produces one row each from the host engine. The printed onset and
steady voice columns are allocated/active voice counts, not CPU time
or a native audioblock measurement. The engine is reset per preset,
then six note events and sixteen 256-frame spans are executed; some mono
presets intentionally allocate only one voice. I1live and I2live are
actual smoothed values at that instant, not target values.

Structural buckets (not unique or a speed ranking):
- 400 have nonzero FM gain and amount; 373 use bandlimiting.
- 52 use band-pass with a nonzero resonance-modulation route.
- 516 have both native insert Delay and Room enabled, 393 store ARP on.
- 147 combine bandlimiting, nonzero FM gain/amount, and both wet inserts;
  11 combine plain band-pass, nonzero FM gain/amount and both wet
  inserts, including the 867 class.
- All six filter/BLEP combinations exist: plain/band-limited LP 471/297,
  BP 45/52, HP 17/24. That is why a preset-specific 867 switch or a
  single low-pass prepared kernel would not cover the target.

The new rows keep both S1 inserts, all 11 hits per drum kit, global
909 delay send 85, all five BREAK loops and 12 held sounding voices.
Tail/ARP correctness is a separate authored-note test; ARP is explicitly
off for held rows even if the preset stores it on. End-state checks on
each exact image confirmed workload; the independent DMA witness was
enabled. Firmware source and fixture match the prior stock testbench.

| Held pair A/B | Elite peak | Pro peak | Overruns Elite / Pro |
| --- | ---: | ---: | ---: |
| 460 + 867 (old hard control) | 13.865 ms | 13.860 ms | 176 / 176 |
| 867 + 827 (Mellostar) | **15.949 ms** | **15.937 ms** | 176 / 176 |
| 867 + 657 (Lost in Space) | 15.683 ms | 15.685 ms | 176 / 176 |
| 867 + 900 (Parallel Sitcoms) | 15.021 ms | 15.022 ms | 176 / 176 |

All failed qualification and triggered the overload guard. 827 and 657
are band-limited LP; 900 is band-limited BP and stores ARP on. The
family counts help shortlist Native tests but do not prove global
worst-case rankings. For 827 in B next to 867, the native state has
kind 0 on both oscillators and phase steps about 0.003–0.016 across
the six notes, which admits a proof-driven one-edge triangle-square
polyBLEP specialization. 867 is plain with kinds 0/2 when warmed, with
nonzero FM modulation; its early smoother can still be in another kind
despite target I2 just above the 2/3 morph boundary.

## Drum handoff measurement (diagnostic code, not stock equivalence)

The previous passive stock trace measured the 808 publication after
both private work and mixing. The opt-in diagnostic patch stores a
32-bit marker just after private work, just after the wait on 909, and
immediately after the ordered mix. It preserves routing but adds guest
instructions; use it for location and approximate bounds, not change
qualification or parity. The observer separately records the ordinary
909 publication. Group the marker events by span and refill using
the symbol and scoring scripts. Test scene is the stock hard 460+867
pair (not the new band-limited case).

Across 162 late callbacks per board with both masks/readiness observed,
median wait on the 909 was 0 µs, median ordered 808 mix about 70 µs
per long stretch, and 808 private work tended to end after 909 published.
Even treating all pre-mix wait and the entire 808 mix as removable for
free advances B by at most 0.201 ms across the whole refill, with
at least 13.698 ms worst remaining. Deferring the ordered mix is not
the main fix. The handoff side should target actual private DSP work or
measured transfer of work across cores, with ownership/callback order
unchanged, rather than a new ready flag whose payoff is small.

Use the parent build script and stock flags after applying just
sched-808-ready.patch to an isolated native source tree. The observer
implementation and window are the same as in critical-path.
Run nm -nS ELF through diag-symbols.py, export the resulting
address:width list to FM1_DNBOX_STAGE_WORDS, and score the resulting
phase-zero observation with score-808-ready.py. Do not enable the
diagnostic marker in a release.
