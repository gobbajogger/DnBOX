"""Host test with verbatim production MIDI FIFO and BLE stream parser excerpts."""
import argparse
import hashlib
from pathlib import Path
import os
import subprocess
import tempfile


def excerpt(path, start, stop):
    src = path.read_bytes()
    a, b = start.encode(), stop.encode()
    if src.count(a) != 1 or src.count(b) != 1:
        raise ValueError(f"ambiguous fixture anchors in {path}")
    lo, hi = src.index(a), src.index(b)
    if not lo < hi:
        raise ValueError(f"out-of-order anchors in {path}")
    return src[lo:hi]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, help="DnBOX repository checkout")
    ap.add_argument("--ble-codec", type=Path, help="Directory of pinned upstream ble_midi.c and headers")
    args = ap.parse_args()
    repo = args.source.resolve()
    loc = Path(__file__).resolve().parent
    us = repo / "firmware/src/usb.c"
    ble = repo / "firmware/src/ble.c"
    fifo = excerpt(us, "/* MIDI rings: 4-byte USB-MIDI event packets */", "static void midi_out_event(")
    link = excerpt(us, "/* MID-15, BLE-16: when the link", "static uint8_t usb_link_st;")
    sysex = excerpt(ble, "static uint8_t ble_sx[16]", "#if X0X_REMOTE_DNR3 && REMOTE_DNR3_FDATA\n/* DNR3 replies")
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        for name, body in (("usb", fifo + link), ("ble_sysex", sysex)):
            path = d / ("dnbox_production_" + name + ".inc")
            path.write_bytes(body)
            print(f"{name}: {hashlib.sha256(body).hexdigest()}", flush=True)
        cmd = [os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
               "-fno-omit-frame-pointer", "-fsanitize=undefined", "-I", str(d),
               "-I", str(repo / "firmware/src/ble"), str(loc / "test_native_ble_app.c")]
        if args.ble_codec:
            q = args.ble_codec.resolve()
            cmd += ["-DDNBOX_TEST_UPSTREAM_CODEC", "-I", str(q), str(q / "ble_midi.c")]
        subprocess.run([*cmd, "-o", str(d/"test")], check=True)
        subprocess.run([d/"test"], check=True)


if __name__ == "__main__":
    main()
