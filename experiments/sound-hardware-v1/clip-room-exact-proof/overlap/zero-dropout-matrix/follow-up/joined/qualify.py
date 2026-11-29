"""Refuse release when the exact diagnostic matrix hasn't qualified."""
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess

run = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/dn-agate")
emu = "fdd1504d8801a69a95c24226357f4b202bbaa345565c80a1bbf861f69a287017"
failures = []
def need(condition, why):
    if not condition:
        failures.append(why)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
for board in ("pro", "elite"):
    results = run / ("results-" + board)
    try:
        log = (run / (board + ".log")).read_text()
        for label, pred in [("XIP free",lambda n:n>=1024), ("pool reserve",lambda n:n==8192), ("pool margin",lambda n:n>=512)]:
            m = re.search(rf"^{label}: (\d+) B", log, re.M)
            need(m is not None and pred(int(m[1])), f"{board}: missing or failing {label}")
        controller = "a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984"
        companion = "305f03a9e0515c1a20defe1367784e6d7debc8e3f7972fe7e26ed448efe1954c"
        seed = (results / "nor.bin").read_bytes()
        need(len(seed) == 0x100000 and hashlib.sha256(seed[0x9d000:]).hexdigest() == companion, f"{board}: bad NOR geometry or companions")
        need(digest(results / "ctl.bin") == controller, f"{board}: controller digest mismatch")
        scene_hashes = {}
        for scene in ("solo","heavy"):
            d = results / scene
            receipt = json.loads((d / "receipt.json").read_text())
            replay_tail = {"solo": "1fdf7b2959fcfbcd245b951a4e276c4f2bae63f5c99f3732cfeb124996c3ef1a", "heavy": "9ad468a521532d4afc32d0f3488884a78b5aa989403670a720e02de207e9ee06"}[scene]
            flash = (d / "flash.bin").read_bytes()
            need(len(flash) == 0x100000 and hashlib.sha256(flash[0x9d000:]).hexdigest() == replay_tail, f"{board}/{scene}: replay changed companions or installed project")
            witness = Path(__file__).parent / "proof" / "receipt.py"
            actual = json.loads(subprocess.check_output([sys.executable, str(witness), str(results/"diagnostic.elf"), str(d), "1"], text=True))
            need(actual == receipt, f"{board}/{scene}: receipt mismatch with replay artifacts")
            hashes = [line.split()[0] for line in (d / "inputs.sha256").read_text().splitlines()]
            need(len(hashes) == 6 and hashes[1] == controller and hashes[2] == hashlib.sha256(seed).hexdigest() and [hashes[0], hashes[3], hashes[5]] ==
                 [digest(results / "diagnostic.fwsc"), emu, digest(results / "diagnostic.elf")],
                 f"{board}/{scene}: unexpected build, emulator or ELF hash")
            scene_hashes[scene] = hashes[4]
            need(hashes[4] == {"solo": "826478d8721a703fcfe0636a47569a3fb658f98eb55901fa45f1a398236f9c8a", "heavy": "3098010cc12f23d1bf4ec8c1b1ddf35502792da3bdd93e38a21ba6a43f10d13b"}[scene], f"{board}/{scene}: fixture hash mismatch")
            need(receipt["peak_us"] <= 10809, f"{board}/{scene}: {receipt['peak_us']} us exceeds 10809 us")
            need(receipt["stale_spans"] == receipt["stale_frames"] == receipt["parity_late"] == 0, f"{board}/{scene}: {receipt['stale_spans']} stale spans / {receipt['parity_late']} late events")
            need(receipt["in_render"] == receipt["worker_gave_up"] == 0, f"{board}/{scene}: render or worker not retired cleanly")
            need(receipt["halves"] == 391 and receipt["raw_frames"] == 233823, f"{board}/{scene}: {receipt['halves']}/391 complete audio halves, {receipt['raw_frames']}/233823 frames")
            need(receipt["midi_notes"] == 6 and receipt["synth_owner"] == 1 and receipt["synth_gates"] == [[n,1] for n in (48,52,55,59,62,67)], f"{board}/{scene}: wrong input")
        need(scene_hashes["solo"] != scene_hashes["heavy"], f"{board}: fixture not independent")
    except (OSError, KeyError, ValueError, IndexError, subprocess.CalledProcessError) as err:
        failures.append(f"{board}: incomplete or invalid evidence ({err})")
print("FAIL: " + "\nFAIL: ".join(failures) if failures else "PASS: pinned solo/heavy dropout gate, both stock profiles")
raise SystemExit(bool(failures))
