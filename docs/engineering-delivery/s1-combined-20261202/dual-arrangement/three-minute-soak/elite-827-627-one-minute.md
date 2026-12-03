# Elite #827 / #627 strict one-minute baseline

Independent DMA recount and RAM hashes verified. Firmware is the pinned tag33 Elite baseline, not a 909 candidate. Six sounding roots per lane, both lanes have delay and room enabled; 11 rows each in 909 and 808, and 5 BREAK loops. Active interval 4.500–64.500 s, 256 dispatches (notes, bend, mod, damper and retriggers), terminal bend/damper checked in RAM. The event tape matches the one-minute Pro harness byte for byte. Not a sweep of every parameter or a real hardware run.

- Peak: **12.920 ms** (2.111 ms over the 10.809 ms target).
- **4,588 / 5,170** active missed refills. Four successive 15 s windows: 1165/1293, 1134/1292, 1124/1293, 1165/1292. This is sustained and not just an isolated startup hiccup.
- **2,301** firmware XRUNs and guard **1** (whole capture). No virtual NOR writes.
- This is a new exact fixture, not a speed comparison versus Pro #867/#900.

| Evidence | SHA-256 |
|---|---|
| Elite ELF | `3d515385f8e494e5670e2ff4f876ed15d7488370088b98b398a7ae66a8b237db` |
| FWSC | `590455cc01be66c92161389148a2a5787e908573c0943d9d2cb9cdd739372d69` |
| Project objects | `9b41ba1950efe936813cb8a87b100faa8699d0d2ac64262a8cb90be2cba2e6f6` |
| NOR | `6d7a22a4af253a02db6997a717b84d7019494d45369aa62c7a1f1c846f2ede8a` |
| Report | `4eb8eb2d57cd1d33f0966bc9bb3f6c652db804aa3d32b15a3dab8c09101bd418` |
| DMA | `e392261fc25dd356093f3e0c196f38ca1cdc7626e438f2109aa295e075b0a601` |

Next: test a source-aligned oscillator optimization on both unlike cases against their respective baselines, retain the authored ARP regression sentinel, and measure independent deadlines alongside sound and memory. No change shipped.
