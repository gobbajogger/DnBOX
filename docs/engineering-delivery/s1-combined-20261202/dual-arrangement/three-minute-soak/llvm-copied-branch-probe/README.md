# LLVM copied-code transfer proof

Offline diagnostic only. No firmware, guard, linker, supported compiler, or
package was changed. See the [original Pro fault](../pro-llvm-reset-cause.md).

On the pinned public PI32 emulator CPU at
`d4afcda318d3e66decfc51bf6e24b2272f6bc86b`, the exact four call bytes from the
Timer5 fault reach the correct flash helper when executed at 0x020097F0
but jump to 0x01C191C6 when the same bytes run at the SRAM address
0x01C11670. The retained PC guard fault reported two bytes after this target.
The corrected SRAM displacement reaches the same flash helper as the
original and preserves the original SRAM return address.

Some destinations exceed the signed 4 MiB range of `call.l` from early SRAM.
For a representative out-of-range target, a short call to a reachable
low-XIP veneer followed by a tail jump reaches the correct far flash helper
and returns to the same SRAM caller. This does not change the original XIP
copy. Do not assume actual firmware veneer space, placement or timing yet.

```sh
python3 test_disp.py
PYTHONPATH=/path/to/pi32v2-isa python3 check_isa.py
# Put the pinned public emulator checkout at emu-src/ alongside guest-probe/.
cargo +1.95.0 run --locked --manifest-path guest-probe/Cargo.toml
```

Five Python tests validate bounds, alignment, the exact observed bytes, same-region
preservation, and the out-of-range route. 20,000 deterministic samples matched the
independent public ISA codec (`058b89bb835d12b194a9f13f51ec153c1d6cc24b`).
The emulator CPU actually executed the call and tail-jump and verified returns.

Still needed: classify the complete target ELF and reject unsupported
relocations, compare direct branches with the independent decoder including
PC-relative data forms and switch tables, and prove that permanent code
never jumps into a reclaimable delay lease. Reserve a verified executable
flash span for any veneers. Apply only to the SRAM copy before its sync /
guard / publication sequence; keep the source flash copy unchanged. Then
audit and boot unmodified control and candidate, compare eligible audio runs,
and account for any added jumps and flash cost. Do not disable runtime or
package safety checks to qualify a candidate.
