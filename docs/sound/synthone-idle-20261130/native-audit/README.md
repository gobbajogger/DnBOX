# Native idle call audit

The manual audit catches relative branches from copied idle code to a helper
that remains in flash. It requires a native ELF and the JieLi toolchain and is
not registered in the ordinary host suite.

```sh
python3 tests/host/s1c_idle_native_audit.py /path/to/x0x.elf \
  --toolchain "$JIELI_TOOLCHAIN" --json /path/to/audit.json
```

The audit checks complete FPU-aware decoding and all direct calls/gotos in
`silent_eligible`, `silent_advance`, and `silent_history`. Both copied islands
must have the same relocation delta. Calls from copied code to the flash-only
history helper must load its linked address unchanged before the register call.
It reports other register calls rather than claiming a general dataflow proof.
The four reported existing calls were independently reviewed: two LFO ticks,
crusher clock, and crusher sample advancement all use the established
`s1_hot_delta` with linked targets inside the hot island.

| Build | Result | ELF SHA-256 | Receipt |
| --- | --- | --- | --- |
| Elite, `3141134` | FAIL, exit 1; both relative helper calls escape the copied range | `938d1e261fc7b7ce307489a6da5f93f5c7a0da20c965fe264a31317a5ef85363` | [JSON](red-3141134-elite.json), [output](red-3141134-elite.txt) |
| Elite, `0b906ca` | PASS, exit 0; 106 direct transfers and two explicit absolute helper calls | `3f92166533a32304cc2f03752337e6e4f77918b4cccf048c48e0a1a03bdac633` | [JSON](green-0b906ca-elite.json), [output](green-0b906ca-elite.txt) |
| Pro, `0b906ca` | PASS, exit 0; 106 direct transfers and two explicit absolute helper calls | `00a521045fc1ec12c0f4777aec2a1992ae028ab053305a96a228d5c4770b3635` | [JSON](green-0b906ca-pro.json), [output](green-0b906ca-pro.txt) |

The failed Elite eligibility call predicts return address `0x01c25f6e`, exactly
the captured RETS, and an incorrect target `0x01c6e87c`; the captured PC was
`0x01c6e87e`. The production correction preserves history semantics and uses
the existing `FM1_XIP_ENTRY` accessor at both call sites.

This check is specific to native branch placement. Host audio/state regressions
and native runtime/timing checks remain separate evidence.
