#!/usr/bin/env python3
"""Pair native timestamp evidence with intended-load proof for every reported preset."""
import ast,csv,json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
prefix=re.compile(r"^(onsetsplit-(elite|pro)-p(\d+)-chi) (witness-0-8500).*?max_us=(\d+).*?guard=(\d+) xruns=(\d+) (\{.*\}) ([0-9a-f]{64})$")
out=csv.writer(sys.stdout)
out.writerow(["program","model","peak_us","guard_activations","firmware_xruns","scored_dma_refills","failed_dma_edges","sound_load_verified","held_voices","delay","room","qualifies","pcm_sha256"])
for line in sys.stdin:
 m=prefix.match(line)
 if not m: continue
 cfg,model,p,run,us,guard,xrun,dma,pcm=m.groups()
 d=ast.literal_eval(dma)
 f=root/cfg/run/"load-proof.json"
 if not f.is_file() or not f.stat().st_size:
  continue
 proof=json.loads(f.read_text())
 if not proof["load_verified"]:
  continue
 if d["dma_scored_halves"] < 600:
  raise ValueError(f"unverified DMA for {cfg}")
 lane=proof["lanes"][0]; missed=d["dma_failed_edge_count"]
 qualifies=int(d["dma_refill_verified"] and int(us)<=10809 and not (int(guard) or int(xrun) or missed))
 out.writerow([p,model,us,guard,xrun,d["dma_scored_halves"],missed,1,len(lane["roots"]),
  int(lane["delay_on"]>0 and lane["delay_mix"]>0),int(lane["room_on"]>0 and lane["room_mix"]>0),qualifies,pcm])
