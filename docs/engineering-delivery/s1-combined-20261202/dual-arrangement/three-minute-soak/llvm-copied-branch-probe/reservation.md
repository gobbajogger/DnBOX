# Pro LLVM scratch relocation reservation

After the retained-relocation build, apply [scratch-reserve.patch](scratch-reserve.patch)
on top of the tracked compatibility patch in a non-shipping checkout; keep the
same Pro nightly-direct build recipe and toolchain. This relink reserves real
XIP addresses immediately after the entry block, without putting the reservation
into either copied region. The firmware must not boot from this blank-reservation
test. No writes to the engine source, BL/ROM guards, boot code, or package defaults.

- Blank veneer span: 0x02000180–0x0200047F (768 B).
- Blank table span: 0x02000480–0x0200107F (3,072 B).
- After relinking: 20 same-target direct repairs and 284 far repairs, which
  deduplicate to 138 actual jump veneers. In total 304 relative repairs remain.
- 216 B of veneer space and 640 B of nominal table space remain in the reservation.
  The native app is 547,428 B (+3,840 B vs the same unreserved diagnostic),
  with 5,244 B of free app flash and unchanged pool margin 688 B.
  The record decoder and integrity header are not built, so this is not the final size.

```sh
PYTHONPATH=/path/to/pi32v2-isa python3 reserve_plan.py /path/to/reserve-build/x0x.elf
```

Planner output is data only; no ELF or image is edited. Every selected SRAM
transfer decodes to its real flash target or allocated low-XIP veneer, and
the second leg of each veneer is separately decoded. The planner rejects
an ELF without the reservation and one whose reservation is already populated.
Reservation ELF SHA-256 `81b20c360258b500ad9b89cd583c67132f3afc9127e22feb80ac31e263721751`;
complete staged plan JSON SHA-256
`958f47d9faba412a7af1ab126d86bc56108fb7c5a050e6c0dc40e4d941f4e72f`.

Next: fill only the declared XIP reservation, bind fixup records to exact source
code bytes, patch only the copied SRAM ranges before guard/sync/publication and
test both stale and damaged records. Independently verify the installed ELF and
its calls plus indirect switch/data and address use. With unchanged ROM, timing
and overload guards, perform a strict no-play emulator boot, lease transition
and then matched playback. No emulator boot or physical result is claimed here.
