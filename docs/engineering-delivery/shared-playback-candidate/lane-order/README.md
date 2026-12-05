# Same-image preset-order diagnosis and ordered mix pilot

Both presets and their held MIDI are held fixed across physical placement; #900 is always on the same core beside 808 in the four comparisons. One sealed vendor build, one controller, fixed route 0x0A in forward and 0x06 in reverse, same fresh boot arm and same runtime selector-injection tick. Both arms disable opportunistic nested work splitting. Core 1 can publish private 808 and synth work without waiting for mix retirement; core 0 still commits 909→808→A→B→BREAK. Diagnostic admission requires two ready Synth One lanes without engaged/trailing ARP, pending preset switch, or held/settling shared bus throws. Firmware defaults and existing Bluetooth stack are unchanged.

| Physical order | Baseline peak | Wait-then-commit peak | Missed refills |
| --- | ---: | ---: | ---: |
| #867/#900 | 13.472 ms | 13.743 ms | same 350/462 IDs |
| #900/#867 | 13.621 ms | 13.757 ms | same 350/462 IDs |

Peak asymmetry shrinks 149→14 µs **by making both orders slower**; do not retain this variant. 638 schedule admissions per candidate with no missing/drop publication; no core timeout. Both first PCM differences at physical half 58 mean sample identity is not proven (these occur before the held notes). The complete strict trace shows no recovered or new physical refill IDs within each same-epoch A/B. The candidate runs after the emulator’s existing-controller boot recovery with radio inactive; this is not physical validation.

The next version, [ready prefix](ready-prefix.patch), commits whichever ordered prefix is already ready while the other core is still working. It preserves the same struct/state and original bus addition order. This removes the cost of serializing work behind the final join rather than accepting slower parity. V2 same-image off/on replays are pending.

The [host protocol oracle](protocol.py) verifies disjoint publication, ordered mix, no mix before ACK in the first version's final-join phase, and no retry of a partial job in the diagnostic rejection path. Passed 112 legal modeled interleavings, 10,000 matched route pairs, and 896 timeout prefixes. This model does not prove memory barriers, sound, or production rollback. The [mirrored receipt checker](verify-mirror.py) checks historical per-preset MIDI identity, terminal named presets and ARP readbacks for supported ELF layouts, not sample-addressed event application throughout.

Separately, the archived authored 808 prefix produced 204→159/462 fewer independent misses and 13.085→12.676 ms in its positively engaged #35/#38 Pro fallback replay (134 explicit starts). Reverse naturally selected 0x06, did not activate and moved from 249→251 under an arm shift; this does not establish a regression caused by the prefix. A separately built order-neutral candidate admits only 0x07/0x0B with both kits placed together and the existing 256-frame/tom predicate, and supports same-image off/on; positive native tests pending. Retest both masks and orders without modifying the natural estimator or release rules.
