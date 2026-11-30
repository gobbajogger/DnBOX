import json
from pathlib import Path
out=Path('/home/agent/dnbox-s1-wheel-arp-20261130/integrated-host-218e4317/build/host/ui-synthone-tape')
report=json.loads((out/'result.json').read_text())
frames=len((out/'warm-frames.txt').read_text().splitlines())
assert report['frames']==frames, f"reported {report['frames']} frames, runtime produced {frames}"
