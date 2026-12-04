import importlib.util
import pathlib
import tempfile
import unittest

here=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('audit',here/'optimization-inventory.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class InventoryTest(unittest.TestCase):
    def test_exact_delta_ignores_patch_offsets_and_separates_context(self):
        def p(offset):
            return f'''--- a/firmware/src/dsp/s1c/s1c.c
+++ b/firmware/src/dsp/s1c/s1c.c
@@ -{offset},3 +{offset},4 @@ float shape(float a)
 int present;
-int x = 1;
+int x = 2;
+int y = 9;
 int next;
'''
        with tempfile.TemporaryDirectory() as t:
            d=pathlib.Path(t);arc=d/'archive';arc.mkdir()
            (arc/'first.patch').write_text(p(100))
            (arc/'alias.diff').write_text(p(300))
            (arc/'different.patch').write_text(p(300).replace('y = 9','y = 8'))
            flags=d/'flags.txt';flags.write_text('-DDNBOX_DIAG_EXAMPLE=1')
            z=m.solve(arc,d/'source',flags)
            self.assertEqual(z['patches_seen'],3)
            self.assertEqual(z['playback_patches'],3)
            self.assertEqual(z['exact_duplicate_groups'][0]['patches'],['alias.diff','first.patch'])
            self.assertEqual(z['missing_flag_implementations'],['DNBOX_DIAG_EXAMPLE'])
    def test_removal_keeps_its_source_path(self):
        p='--- a/firmware/src/dsp/test.c\n+++ /dev/null\n@@ -1 +0,0 @@\n-int example;'
        self.assertEqual(m.parse(p)[0]['path'],'firmware/src/dsp/test.c')

if __name__=='__main__':unittest.main()
