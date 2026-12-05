from pathlib import Path
import sys
for path in sys.argv[1:]:
    has_enter=has_leave=False
    for line in (Path(path)/'run.log').read_text().splitlines():
        if line.startswith('dnbox-peer-budget,enter,'):has_enter=True
        if line.startswith('dnbox-peer-budget,leave,'):has_leave=True
    assert has_enter and has_leave, f'{path}: missing peer-budget observer rows'
