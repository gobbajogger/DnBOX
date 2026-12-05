# Pro wet six-plus-six screen for the opt-in 909 rule

Pinned Pro stock FWSC 9ef4baa18538eaf496dc64e21c7263c4fd6a2130df2b87890dc02a0e0b99e956 and opt-in FWSC 55ab826175e9631ef2fac745b64c24ca85a325a4b2b0be4a04f1108e7f16a859, +16 B flash and 1,944 B free, unchanged RAM split. Actual Pro donor, stock controller, same held MIDI and production-saved #867/#900 pair in both orders. Both model-specific ABI targets are checked. The passive callback witness did not change scheduling. Each 6.5-second replay verified simultaneous six gated voices on both lanes and both wet returns at 51–58 callback ends, plus whole-capture independent DMA evidence and untouched NOR.

| Pro Bass A / B | Peak stock → flagged | DMA misses /496 | Firmware XRUN | Guard |
| --- | ---: | ---: | ---: | ---: |
| #867 / #900 | 12.655 → 12.648 ms | 146 → 147 | 73 → 75 | 1 → 1 |
| #900 / #867 | 12.788 → 12.763 ms | 161 → 161 | 81 → 81 | 1 → 1 |

This is not a heavy-load progression: conservative decision is leave the rule disabled by default. Individual edge IDs can shift after a miss; the aggregate gate remains red and does not constitute a same-work comparison. Preserve the specific Elite factory diagnostic win, but now isolate the largest common S1 renderer cost on matched worst callbacks, rather than spending a minute run on this rule alone. Exact receipt SHA-256 779adb5c2b5733812810ea96088c53de209f3622a738a3501386451eb2524250. Run the two launchers from the lab as documented for the Elite case; stage each Pro app with the exact historical Pro donor via stage.py, and run verify-pro-heavy.py then compare hashes.
