"""Produce disposable virtual NOR for the loaded wet 518 heavy benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import wave
import zlib

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("model", choices=("elite", "pro"))
parser.add_argument("output", type=Path)
parser.add_argument("--build", type=Path, help="alternate build directory containing model directories and raw packages")
parser.add_argument("--model-build", type=Path, help="alternate per-model artifact directory")
parser.add_argument("--six-held", action="store_true", help="stage the wet six-voice MIDI fixture with sequenced Chicago, kits and BREAK")
parser.add_argument("--s1-owner", choices=("a", "b"), default="a")
parser.add_argument("--preset", type=int, choices=(21, 518, 607), default=518)
parser.add_argument("--seed", type=Path, help="optional model-matched warm NOR for retained calibration/settings")
parser.add_argument("--fdata-only", action="store_true", help="prepare a factory-bank boot seed without test project or sample")
parser.add_argument("--mixer-delay", type=int, metavar="1..127",
                    help="enable the 909's global mixer delay send at this pot value")
parser.add_argument("--split-pack", type=Path, required=True)
args = parser.parse_args()
if args.mixer_delay is not None and (args.fdata_only or not 1 <= args.mixer_delay <= 127):
    parser.error("--mixer-delay needs a project and a pot value from 1 through 127")
if not args.six_held and (args.s1_owner != "a" or args.preset != 518):
    parser.error("the archived arp tape requires preset 518 on part A")
source, output = args.source.resolve(), args.output.resolve()
sys.path.insert(0, str(source / "tools"))
import add_ctl
from fm1_rescue import package_flash_image
from sampleio import SLOT_DATA_OFF, user_slot

here = Path(__file__).resolve().parent
tag = "smk37-elite" if args.model == "elite" else "smk37"
build_dir = args.build.resolve() if args.build else source / "build"
model_dir = args.model_build.resolve() if args.model_build else build_dir / tag
package_path = (model_dir if args.model_build else build_dir) / f"x0x-{tag}.fwsc"
raw = package_path.read_bytes()
template = (here.parent / f"pinned-{args.model}.fwsc").read_bytes()
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(template) == {
    "elite": "95b3195f4767ef5df33b365197b01203873e5eec3d7fa497c73e5e509484a4a6",
    "pro": "ce67d560eebd03cb8b9087f7723b1e0b71fb7cca256184cdfdd55a8c27c708b8",
}[args.model]
controller = add_ctl.controller_of(add_ctl.logical_of(template)[1])
assert sha(controller) == "a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984"
package = add_ctl.add(raw, controller)
protected = package_flash_image(package)
assert len(protected) == 0x9d000
nor = bytearray(args.seed.read_bytes() if args.seed else b"\xff" * 0x100000)
assert len(nor) == 0x100000
nor[:len(protected)] = protected
for name, start, length in [
    ("xdata", 0xad000, 8192),
    ("fittab", 0xfe000, 4096),
]:
    data = (model_dir / f"{name}.img").read_bytes()
    assert len(data) == length
    nor[start:start + length] = data
nor[0xaf000:0xaf010] = b"SMK37DATAX0X\0\0\0\0"
pack = args.split_pack.read_bytes()
assert len(pack) == 85380 and sha(pack) == "d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43"
nor[0xe3000:0xf4000] = pack[:0x11000]
nor[0xd2000:0xd6000] = pack[0x11000:].ljust(0x4000, b"\xff")

output.mkdir()
manifest = dict(
    model=args.model,
    package_sha256=sha(raw),
    emulator_package_sha256=sha(package),
    controller_template_sha256=sha(template),
    controller_sha256=sha(controller),
    elf_sha256=sha((model_dir / "x0x.elf").read_bytes()),
    fdata_sha256=sha(pack),
)
if not args.fdata_only:
    objects = output / "project.objects"
    kinds = ("2", "0") if args.s1_owner == "a" else ("0", "2")
    command = [here / "project-builder", *kinds, "2", objects, args.split_pack.resolve(),
               "1" if args.six_held else "0", str(args.preset)]
    if args.mixer_delay is not None:
        command.append(str(args.mixer_delay))
        manifest["mixer_delay_909"] = args.mixer_delay
    subprocess.run(command, check=True)
    saved = objects.read_bytes()
    pos = 0
    for object_id in range(7):
        size, = struct.unpack_from("<I", saved, pos)
        pos += 4
        payload = saved[pos:pos + size]
        pos += size
        assert len(payload) == size <= 3840
        start = 0x9d000 + object_id * 8192
        nor[start:start + 8192] = b"\xff" * 8192
        if not payload:
            continue
        header = struct.pack("<IHH5I", 0x30583058, object_id, 0, 1, size,
                             zlib.crc32(payload), 0xffffffff, 0xffffffff)
        nor[start:start + 32] = header + struct.pack("<I", zlib.crc32(header))
        nor[start + 256:start + 256 + size] = payload
    assert pos == len(saved)
    # Slot two now ends at 0xe5000. Keep native sample rate with a two-second cut
    # of the known loop so this input exercises the full-rate decoder.
    sample = source / "assets/factory-breaks/909FL.wav"
    with wave.open(str(sample)) as wav:
        assert (wav.getsampwidth(), wav.getnchannels(), wav.getframerate()) == (2, 1, 44100)
        frames = 88200
        samples = struct.unpack(f"<{frames}h", wav.readframes(frames))
    slot_start, slot_end = 0xd6000, 0xe3000
    header, audio = user_slot("909FL", [(samples, 60, 0, 127)], 44100, slot_end - slot_start)
    assert audio == (sample.parent / "909FL.adpcm").read_bytes()[:len(audio)]
    assert slot_start + SLOT_DATA_OFF + len(audio) <= slot_end
    nor[slot_start:slot_end] = b"\xff" * (slot_end - slot_start)
    nor[slot_start:slot_start + len(header)] = header
    data_start = slot_start + SLOT_DATA_OFF
    nor[data_start:data_start + len(audio)] = audio
    assert manifest["fdata_sha256"] == sha(nor[0xe3000:0xf4000] + nor[0xd2000:0xd2000 + len(pack) - 0x11000])
    manifest.update(preset_a=args.preset if args.s1_owner == "a" else 0,
                    preset_b=args.preset if args.s1_owner == "b" else 0,
                    arp_a=not args.six_held, s1_owner=args.s1_owner, project_sha256=sha(saved),
                    sample_frames=frames, sample_rate=44100, sample_sha256=sha(audio))
(output / "bench.fwsc").write_bytes(package)
(output / "seed.bin").write_bytes(nor)
manifest["seed_sha256"] = sha(nor)
(output / "inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")
