from pathlib import Path
import sys
src=Path(sys.argv[1]); run=(src/'run.log').read_text()
assert 'dnbox-peer-dsp-recurrence,' in run,'No instrumentation of repeated DSP state'
assert any(r.endswith(',1') for r in run.splitlines() if r.startswith('dnbox-peer-dsp-recurrence,')), 'The probe never bypassed the suspect early return'
