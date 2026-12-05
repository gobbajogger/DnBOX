"""Format the 32-bit playback fields for the passive emulator observer."""
import sys

fields = {}
for line in sys.stdin:
    if len(f := line.split()) != 4:
        continue
    a, size, kind, name = f
    if name in ("eng_fx_done", "eng_fx_n", "audio_xruns"):
        if int(size, 16) != 4:
            raise SystemExit(f"Unexpected {name} field width")
        fields[name] = (int(a, 16), kind)
    if name == "x0x_dbg":
        if int(size, 16) != 13 * 4:
            raise SystemExit("Unexpected x0x_dbg layout; check the linked struct")
        # x0x_dbg.halves is word 1; x0x_dbg.last_us is word 8.
        fields["completed_halves"] = (int(a, 16) + 4, kind)
        fields["last_us"] = (int(a, 16) + 32, kind)
if len(fields) != 5:
    raise SystemExit("Expected the five native render observation fields")
for name, (a, kind) in fields.items():
    print(f"{a:08x} 00000004 {kind} {name}")
