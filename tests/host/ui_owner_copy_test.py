#!/usr/bin/env python3
"""Owner's forbidden on-screen copy must not return through literal UI strings."""
from pathlib import Path
import re,unittest
S=(Path(__file__).resolve().parents[2]/'firmware/src/app/ui.c').read_text()
def unapproved_knob_prefix(source):
 # FINAL-REFERENCES (23 Nov): no knob-number prefixes ("K5 A", "K5DECAY", "K5  ENGINE") on any
 # page. Stage captions keep their own stage letter, bound per stage.
 if re.search(r'put_s\(\s*\w+\s*,\s*"K"\s*\)|"K%d|"K[1-8][ A-Z]',source):return True
 adsr='physical_stage_label(label,e.slot[k],"ADSR"[k],matrix_value(pg.r[p][e.slot[k]]));'
 amp_decay='text_r(vx-5,y,&FONT_T,"DECAY",edited?SOUND_INK:SOUND_GRAY);'
 if source.count(adsr)!=1 or source.count(amp_decay)!=1:return True
 if "physical_stage_label(label,0,'D',raw);" in source:return True
 if source.count('*end++=stage;*end++=\' \';')!=1:return True
 return source.count('*end++ = "ADSR"[k]; *end++ = \' \';')!=1
class Copy(unittest.TestCase):
 def test_instruction_literals_absent(self):
  for text in ('C/D COUNT C#/D# PAGE','A KEYS ','? (NO CYCLE COUNTER)','NO IMAGE',': RUN PERF TEST',': RUN IT AGAIN','KNOBS ',': YES',': NO'):
   with self.subTest(text=text):self.assertFalse('"'+text+'"' in S,text)
 def test_button_prefixes_absent(self):
  for text in ('UI_CAP_SEL "  YES"','UI_CAP_HOME "  NO"'):
   with self.subTest(text=text):self.assertFalse(text in S,text)
 def test_required_stage_identity_is_narrowly_allowed(self):
  self.assertFalse(unapproved_knob_prefix(S))
 def test_knob_number_prefix_rejected(self):
  self.assertTrue(unapproved_knob_prefix(S+'\nput_s(label,"K");'))
  self.assertTrue(unapproved_knob_prefix(S+'\nstatic const char *x="K5 DECAY ";'))
  self.assertTrue(unapproved_knob_prefix(S.replace('"ADSR"[k],matrix_value','"DASR"[k],matrix_value')))
  self.assertTrue(unapproved_knob_prefix(S.replace('*end++ = "ADSR"[k]; *end++ = \' \';','*end++ = \'A\'; *end++ = \' \';')))
if __name__=='__main__':unittest.main()
