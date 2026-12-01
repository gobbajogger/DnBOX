import struct
import unittest

from parameter_witness import parse_authored_parameters, verify_authored_parameters


class ParameterWitnessTests(unittest.TestCase):
    def setUp(self):
        self.words = [0x3f800000 + i for i in range(150)]
        self.line = "AUTHORED_PARAMS_U32 " + " ".join(f"{word:08x}" for word in self.words)
        self.ram = bytes(16) + struct.pack("<150I", *self.words) + bytes(16)

    def test_complete_loader_record(self):
        self.assertEqual(parse_authored_parameters("preset detail\n" + self.line + "\n"), self.words)
        row = verify_authored_parameters(self.ram, 16, self.words)
        self.assertTrue(row["authored_parameters_verified"])
        self.assertEqual(row["authored_parameter_count"], 150)

    def test_every_single_parameter_mutation_is_rejected(self):
        for index in range(150):
            changed = bytearray(self.ram)
            changed[16 + 4 * index] ^= 1
            row = verify_authored_parameters(changed, 16, self.words)
            self.assertFalse(row["authored_parameters_verified"])
            self.assertEqual(row["mismatched_parameter_ids"], [index])

    def test_signed_zero_is_not_silently_normalized(self):
        words = [0] * 150
        changed = bytearray(600)
        struct.pack_into("<I", changed, 52, 0x80000000)
        self.assertEqual(verify_authored_parameters(changed, 0, words)["mismatched_parameter_ids"], [13])

    def test_missing_partial_duplicate_and_malformed_records(self):
        for text in ("", self.line.rsplit(" ", 1)[0], self.line + "\n" + self.line,
                     self.line.replace("3f800000", "not-hex!")):
            with self.assertRaises(ValueError):
                parse_authored_parameters(text)

    def test_invalid_manifest_and_truncated_ram(self):
        for words in (None, self.words[:-1], [True] * 150, [-1] * 150, [1 << 32] * 150):
            with self.assertRaises(ValueError):
                verify_authored_parameters(self.ram, 16, words)
        for data, offset in ((self.ram[:599], 0), (self.ram, -1), (self.ram, 33)):
            with self.assertRaises(ValueError):
                verify_authored_parameters(data, offset, self.words)


if __name__ == "__main__":
    unittest.main()
