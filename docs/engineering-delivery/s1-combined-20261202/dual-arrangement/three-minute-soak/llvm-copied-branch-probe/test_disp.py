import unittest
from disp import CALL, GOTO, LO, HI, decode, encode, relocate

class CopiedPI32(unittest.TestCase):
    def test_trace(self):
        # Reconstructed original audited sites; not executable device tooling.
        data = bytes.fromhex("80 ea a9 3d")
        self.assertEqual(decode(data, 0x020097F0), (CALL, 0x02011346))
        self.assertEqual(decode(data, 0x01C11670), (CALL, 0x01C191C6))
        out = relocate(data, 0x020097F0, 0x01C11670, 0x02011346, 0x02011346)
        self.assertEqual(decode(out, 0x01C11670), (CALL, 0x02011346))

    def test_same_residency(self):
        xip, ram = 0x02000180, 0x01C08000
        for op in CALL, GOTO:
            original = encode(op, xip, xip + 0x300)
            self.assertEqual(original, relocate(original, xip, ram, xip+0x300, ram+0x300))

    def test_range_and_alignment(self):
        pc = 0x01C08000
        for op in CALL, GOTO:
            for n in LO, HI, 0, -2:
                self.assertEqual(decode(encode(op, pc, pc+4+n), pc), (op, pc+4+n))
            for n in LO-2, HI+2, 3:
                with self.assertRaises(ValueError):
                    encode(op, pc, pc+4+n)

    def test_fail_closed_mismatch(self):
        for data in bytes(4), encode(GOTO, 0x020097F0, 0x02011348):
            with self.assertRaises(ValueError):
                relocate(data,0x020097F0,0x01C11670,0x02011346,0x02011346)

    def test_far_flash_with_low_xip_veneer(self):
        src_flash, src_ram, veneer, far = 0x020001ca, 0x01c0804a, 0x02000160, 0x0206a000
        orig = encode(CALL, src_flash, far)
        with self.assertRaises(ValueError):
            relocate(orig,src_flash,src_ram,far,far)
        # First instruction keeps the call/return semantics; the veneer tail-jumps.
        one = relocate(orig,src_flash,src_ram,far,veneer)
        two = encode(GOTO,veneer,far)
        self.assertEqual(decode(one,src_ram),(CALL,veneer))
        self.assertEqual(decode(two,veneer),(GOTO,far))
        self.assertEqual(decode(orig,src_flash),(CALL,far))  # identical XIP fallback
if __name__ == "__main__":
    unittest.main()
