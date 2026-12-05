import io
import unittest
from normalize_capture import parse


class MockLines:
    def __init__(self, text):
        self.text = text

    def open(self):
        return io.StringIO(self.text)


class CaptureV2(unittest.TestCase):
    def test_actual_store_and_callee_pairs(self):
        text = """dnbox-stage 12672000002 1c7c0e8 0 [1, 19]
dnbox-room2,12672007000,0,0,0,0200bbea,19,11,11,0,0,0,01c61e88,01c75200,01c75600,17,1,00000000,0200b8f8
dnbox-room2,12672008000,0,0,0,0200c2ee,19,11,11,0,0,0,00000000,00000000,00000000,0,0,00000000,00000000
dnbox-stage 12672008002 1c7c0dc 0 [1, 20]
dnbox-stage 12672008003 1c7c0e8 0 [0, 20]
"""
        start, ready, end, close = list(parse(MockLines(text)))
        self.assertEqual(start["half"], 19)
        self.assertEqual((ready["pc"], ready["raw_pc"]), ("0200b8f4", "0200bbea"))
        self.assertEqual((end["pc"], end["raw_pc"]), ("0200b8f8", "0200c2ee"))
        self.assertEqual(close["half"], 20)
        self.assertEqual(close["completion_store"], 12672008002)

    def test_close_without_counter_rejected(self):
        with self.assertRaises(ValueError):
            list(parse(MockLines("dnbox-stage 12672000008 1c7c0e8 0 [0, 20]\n")))
