#!/usr/bin/env python3
"""Fail-closed decoder checks for the scoped PI32 dispatch transfer audit."""
import unittest

import synthone_mod_native_audit as audit


class TransferAuditTest(unittest.TestCase):
    def check_rows(self, rows, size, tables=()):
        return audit.inspect_function("drain", 0x1000, size, rows, {}, 0x1000, 0x1100, tables)

    def test_variable_length_signed_relative_transfers(self):
        rows = audit.decode("""
 1000: 00 00 00 00 00 00 call 10 <helper : 1010 >
 1006: 00 00 goto -8 <drain : 1000 >
 1008: 00 00 00 00 r0 = 1
""")
        result = self.check_rows(rows, 12)
        self.assertFalse(result["errors"])
        self.assertEqual([x["target"] for x in result["direct_transfers"]], ["0x1010", "0x1000"])

    def test_relative_escape_is_rejected(self):
        result = self.check_rows(audit.decode("1000: 00 00 call 254 <outside : 1100 >"), 2)
        self.assertIn("leaves copied code", result["errors"][0])

    def test_inconsistent_annotation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "annotation"):
            self.check_rows(audit.decode("1000: 00 00 call 2 <bad : 1008 >"), 2)

    def test_gap_and_unknown_instruction_are_rejected(self):
        for text in ("1002: 00 00 rets", "1000: 00 00 <unknown instruction>"):
            with self.assertRaisesRegex(ValueError, "decoding"):
                self.check_rows(audit.decode(text), 4 if "1002" in text else 2)

    def test_switch_table_bytes_are_data_and_branch_is_reported(self):
        rows = audit.decode("""
1000: 00 01 tbb [r0]
1002: 02 < 2 : 0x2 >
1003: 03 < 3 : 0x3 >
1004: 00 00 rets
""")
        result = self.check_rows(rows, 6, ((0x1002, 0x1004, "table"),))
        self.assertFalse(result["errors"])
        self.assertEqual(result["data_bytes"], 2)
        self.assertEqual(len(result["table_transfers"]), 1)
        self.assertEqual(result["instructions"], 2)

    def test_unmarked_data_is_not_silently_decoded(self):
        with self.assertRaisesRegex(ValueError, "decoding"):
            self.check_rows(audit.decode("1000: 02 < 2 : 0x2 >"), 1)

    def test_register_immediate_and_call_barrier(self):
        rows = audit.decode("""
1000: 00 00 00 00 00 00 r8 = 8192 <xip : 2000 >
1006: 00 00 call r8
1008: 00 00 call r8
""")
        self.assertEqual(audit.absolute_entry(rows, 1, "r8"), 0x2000)
        self.assertIsNone(audit.absolute_entry(rows, 2, "r8"))

    def test_all_bend_id_clones_selected(self):
        symbols = {n: (0x1000, 2) for n in ("drain", "midi_in", "apply_param", "apply_base",
                    "s1_patch_boundary", "original_sound_bend_id", "original_sound_bend_id.895")}
        names = audit.select_functions(symbols)
        self.assertIn("original_sound_bend_id.895", names)

    def test_xip_wrapper_required_not_comment(self):
        source = "void apply_param(void) { /* FM1_XIP_ENTRY(s1_part_mod)(p, v); */ s1_part_mod(p, v); }"
        checks = audit.check_source_calls(source, "apply_param", ("s1_part_mod",))
        self.assertFalse(checks[0]["pass"])
        source = "void apply_param(void) { FM1_XIP_ENTRY(s1_part_mod)(p, v); }"
        self.assertTrue(audit.check_source_calls(source, "apply_param", ("s1_part_mod",))[0]["pass"])


if __name__ == "__main__":
    unittest.main()
