#!/usr/bin/env python3
import argparse,csv,sys
from pathlib import Path
a=argparse.ArgumentParser()
a.add_argument("results"); a.add_argument("primary", nargs="+"); a.add_argument("--pro-only", required=True); a.add_argument("--names", required=True)
args=a.parse_args()
primary={int(p) for f in args.primary for p in Path(f).read_text().split()}
proonly={int(p) for p in Path(args.pro_only).read_text().split()}-primary
require={(p,m) for p in primary for m in ("elite","pro")}|{(p,"pro") for p in proonly}
names={int(r["program"]):r["name"] for r in csv.DictReader(open(args.names))}
rows={(int(r["program"]),r["model"]):r for r in csv.DictReader(open(args.results))}
print(f"Runtime-verified rows: {len(require & rows.keys())}/{len(require)}; presets with both boards: {sum(all((p,m) in rows for m in ('elite','pro')) for p in primary)}/{len(primary)}.")
if require-rows.keys():
 print("Outstanding:",*[f"{p}/{m}" for p,m in sorted(require-rows.keys())])
print("Worst currently verified:")
for (p,m),r in sorted(rows.items(),key=lambda x:-int(x[1]["peak_us"]))[:12]:
 print(p,m,names[p],r["peak_us"],"us; guard",r["guard_activations"],"XRUN",r["firmware_xruns"],"failed DMA",r["failed_dma_edges"])
for m in ("elite","pro"):
 subset=[r for (p,b),r in rows.items() if b==m and (p,b) in require]
 print(m,len(subset),"valid rows;",sum(int(r["qualifies"]) for r in subset),"pass; ",sum(bool(int(r["guard_activations"])) for r in subset),"used guard; ",sum(bool(int(r["failed_dma_edges"])) for r in subset),"missed independent DMA.")
sys.exit(0 if require<=rows.keys() else 1)
