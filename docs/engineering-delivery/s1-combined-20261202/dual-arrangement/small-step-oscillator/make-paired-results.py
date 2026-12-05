import re,sys
from pathlib import Path
summary={}
for line in Path(sys.argv[1]).read_text().splitlines():
    p=line.split()
    if not p: continue
    try:
        cases=p[0].split("-",2)
        us=int(p[3].split("=")[1])
        bad=int(p[4].split("=")[1])
        guard=int(re.search(r"guard=(\d+)",line)[1])
        dma=int(re.search(r"'dma_failed_edge_count': (\d+)",line)[1])
        halves=int(re.search(r"'dma_scored_halves': (\d+)",line)[1])
    except (IndexError, ValueError, TypeError) as e:
        raise ValueError(f"unscored row: {line}") from e
    summary[(*cases,p[1])]=(us,bad,guard,dma,halves)
for model in ['elite','pro']:
    print(f"| {model.title()} preset case | Previous peak / XRUNs / DMA failures | Split correction | Integer edge |")
    print("| --- | ---: | ---: | ---: |")
    for p in ['p827-827','p827-867','p657-900','p291-291','p900-900-arp','p620-900-arp','p35-38-arp','p827-chi','pchi-827','p900-chi']:
        def fmt(key):
            row=summary.get((key,model,p,'witness-0-8500'))
            return f"{row[0]/1000:.3f} / {row[1]} / {row[3]}" if row else 'not run'
        values=[fmt(x) for x in ('combo','cand','intedge')]
        if all(x=='not run' for x in values): continue
        print('| '+' | '.join([p[1:],*values])+' |')
    print()
