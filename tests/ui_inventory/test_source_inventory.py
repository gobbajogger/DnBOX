# SPDX-License-Identifier: GPL-3.0-only
import tempfile, unittest
from pathlib import Path
from source_inventory import inventory, functions

class SourceInventoryTests(unittest.TestCase):
    def test_lexical_braces_and_declarations(self):
        text='static void declared(void);\nstatic void paint(void) { /* } */ cv_text("}"); }\n'
        rows=functions('ui.c',text)
        self.assertEqual([r['symbol'] for r in rows],['paint'])
        self.assertIn('cv_text',rows[0]['calls'])

    def test_new_route_is_independent_of_walker_output(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);app=root/'firmware/src/app';app.mkdir(parents=True)
            p=app/'ui.c';p.write_text('static void leaf(void) { cv_rect(0); }\nstatic void screen(void) { leaf(); }\n')
            before=inventory(root)
            p.write_text('\n\n'+p.read_text()+'#if UNKNOWN_BOARD\nstatic void uncovered(void) { cv_text(0); }\n#endif\n')
            after=inventory(root)
            self.assertEqual({r['id'] for r in after['renderers']}-{r['id'] for r in before['renderers']},{'firmware/src/app/ui.c::uncovered'})
            self.assertNotEqual(before['sources'],after['sources'])
            self.assertEqual(after['status'],'REVIEW_REQUIRED')
            self.assertFalse(after['visualApproval'])

    def test_canvas_variants_can_share_a_function_tail(self):
        text = ("#if X0X_UI_SMALL_CANVAS\n"
                "static void draw(void) { cv_window(0);\n"
                "#else\n"
                "static void draw(void) { cv_begin(0);\n"
                "#endif\n"
                "cv_rect(0); }\n")
        rows = {row['id']: row for row in functions('main_fm1.c', text)}
        banded = rows['main_fm1.c::draw@banded']
        full = rows['main_fm1.c::draw']
        self.assertEqual(banded['calls'], ['cv_rect', 'cv_window'])
        self.assertEqual(full['calls'], ['cv_begin', 'cv_rect'])
        self.assertEqual(banded['opening'], text.index('{'))
        self.assertEqual(full['opening'], text.rindex('{'))
        self.assertEqual(banded['end'], full['end'])

    def test_inventory_preserves_both_clip_canvas_painters(self):
        root = Path(__file__).resolve().parents[2]
        renderers = {row['id']: row for row in inventory(root)['renderers']}
        prefix = 'firmware/src/app/main_fm1.c::'
        for symbol, full_call, band_call in (
            ('smk_clip_lcd_draw', 'cv_begin', 'cv_window'),
            ('ck_page_draw', 'ck_draw_field', 'ck_draw_field'),
        ):
            self.assertIn(full_call, renderers[prefix + symbol]['calls'])
            self.assertIn(band_call, renderers[prefix + symbol + '@banded']['calls'])

    def test_tape_and_striped_renderer_identities(self):
        root = Path(__file__).resolve().parents[2]
        tape = 'firmware/src/app/canvas_tape_replay.h'
        smc = 'firmware/src/app/smc_mixer.c'
        rows = {row['id']: row for path in (tape, smc)
                for row in functions(path, (root / path).read_text())}
        self.assertIn('cv_tape_commands_hash', rows[tape + '::cv_tape_tiles']['calls'])
        self.assertNotIn('cv_tape_commands_hash', rows[tape + '::cv_tape_tiles@nonfinal']['calls'])
        self.assertIn('smc_grid_rect', rows[smc + '::smc_ui_grid@striped']['calls'])
        self.assertNotIn('smc_grid_rect', rows[smc + '::smc_ui_grid']['calls'])
        inventoried = {row['id'] for row in inventory(root)['renderers']}
        self.assertIn(smc + '::smc_ui_strip_value@striped', inventoried)

    def test_empty_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):inventory(Path(td))

    def test_unknown_function_grammar_remains_a_gap(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);app=root/'firmware/src/app';app.mkdir(parents=True)
            (app/'ui.c').write_text('static void known(void) { cv_rect(0); }\nstatic widget_t future(void) { cv_text(0); }\n')
            audit=inventory(root)
            self.assertEqual([r['symbol'] for r in audit['unparsedPaintSites']],['cv_text'])

    def test_ck_annotations_do_not_hide_native_painters(self):
        rows=functions('main_fm1.c','CK_FN static void ck_kbd(void) { cv_rect(0); }\n')
        self.assertEqual([r['symbol'] for r in rows],['ck_kbd'])

if __name__=='__main__':unittest.main()
