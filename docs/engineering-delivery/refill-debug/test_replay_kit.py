import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from replay_kit import KitError, digest, verify

def spec(name, payload):
    return {"name": name, "sha256": sha256(payload).hexdigest()}

class ReplayKitTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.kit = self.root / "kit.json"
        payload = {
            "elf": b"elf", "firmware": b"fw", "runner": b"runner",
            "effective_arguments": b"argv", "transport": b"play",
            "forward_project": b"one", "mirror_project": b"two",
            "forward_midi": b"left", "mirror_midi": b"right",
        }
        self.common = {key: spec(key, val) for key,val in payload.items()
                       if key in ("elf","firmware","runner","effective_arguments","transport")}
        self.profile = {key: spec(key, val) for key,val in payload.items() if key not in self.common}
        for key,val in payload.items():
            (self.root/key).write_bytes(val)
        self.data = {
            "schema":1, "source_commit":"a"*40, "model":"pro", "clock_mhz":360,
            "common":self.common, "short":{"shot_ms":4580,"through_edge":324,
                                            "artifacts":self.profile}
        }
        self.write()

    def write(self):
        self.kit.write_text(json.dumps(self.data))

    def test_exact_inputs_lock_to_manifest_and_pin_the_short_scope(self):
        receipt = verify(self.kit,self.root)
        self.assertEqual(receipt["manifest_sha256"],digest(self.kit))
        self.assertEqual(receipt["short"]["through_edge"],324)
        self.assertEqual(receipt["common"]["elf"], self.common["elf"]["sha256"])
        self.assertEqual(len(receipt["short"]["artifacts"]),4)

    def test_rejects_changed_executable(self):
        (self.root/"elf").write_bytes(b"other")
        with self.assertRaisesRegex(KitError,"elf.*digest"):
            verify(self.kit,self.root)

    def test_rejects_missing_mirror_input(self):
        (self.root/"mirror_midi").unlink()
        with self.assertRaisesRegex(KitError,"mirror_midi"):
            verify(self.kit,self.root)

    def test_rejects_forward_mislabeled_as_mirror(self):
        self.profile["mirror_midi"] = self.profile["forward_midi"].copy()
        self.write()
        with self.assertRaisesRegex(KitError,"mirror"):
            verify(self.kit,self.root)

    def test_rejects_unbounded_short_run(self):
        self.data["short"]["shot_ms"] = 60000
        self.write()
        with self.assertRaisesRegex(KitError,"short"):
            verify(self.kit,self.root)

    def test_rejects_path_traversal(self):
        self.common["elf"]["name"] = "../outside"
        self.write()
        with self.assertRaisesRegex(KitError,"filename"):
            verify(self.kit,self.root)

    def test_rejects_split_manifest_schema(self):
        self.kit.write_text('{"schema": 1, "schema": 2}')
        with self.assertRaisesRegex(KitError,"duplicate"):
            verify(self.kit,self.root)

if __name__=="__main__":
    unittest.main()
