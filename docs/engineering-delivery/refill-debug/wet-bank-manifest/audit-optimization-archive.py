"""Inventory every tracked patch/diff in the two pinned firmware trees.

Source presence, exact duplicate equivalence, and timing are separate facts.
Does not modify the source or run a benchmark.
"""
from collections import Counter, defaultdict
from pathlib import Path
import csv,hashlib,importlib.util,json,re,subprocess,sys

root=Path(__file__).resolve().parent
repo=Path(sys.argv[1])
source=sys.argv[2];draft=sys.argv[3]
inv=next((root/'draft/docs/engineering-delivery').rglob('optimization-inventory.py'))
spec=importlib.util.spec_from_file_location('archive_inventory',inv)
parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
def git(*a):
    return subprocess.check_output(['git','-C',str(repo),*a])
def listing(rev):
    out={}
    for line in git('ls-tree','-rz','--full-tree',rev).split(b'\0'):
        if not line:continue
        ref,name=line.split(b'\t',1)
        if ref.split()[1]==b'blob':
            out[name.decode()]=ref.split()[2].decode()
    return out
lists=[listing(r) for r in (source,draft)]
pointer=defaultdict(set)
for tree,rev in zip(lists,(source,draft),strict=True):
    for p,s in tree.items():
        if re.search(r'\.(?:patch|diff)(?:\.txt)?$',p,re.I):pointer[p,s].add(rev)
obj=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
rows=[];checked=defaultdict(list)
ctx_file=root/'draft/docs/engineering-delivery/historical-audio-recheck/current-context-scan.tsv'
with ctx_file.open() as f:
    context={r['archive']:(r['forward_context_matches'],r['reverse_context_matches']) for r in csv.DictReader(f,delimiter='\t')}
for (name,oid),revs in sorted(pointer.items()):
    obj.stdin.write((oid+'\n').encode());obj.stdin.flush()
    h,kind,n=obj.stdout.readline().split()
    if h.decode()!=oid or kind!=b'blob':raise ValueError((name,h,kind))
    raw=obj.stdout.read(int(n));assert obj.stdout.read(1)==b'\n'
    hunks=parser.parse(raw.decode(errors='replace'))
    files=sorted({x['path'] for x in hunks})
    audio_files=[p for p in files if parser.is_audio(p)]
    family=parser.targets(audio_files) if audio_files else ['diagnostic_or_nonplayback']
    flat=defaultdict(list)
    for x in hunks:flat[x['path']].extend(x['delta'])
    digest=parser.key(sorted(flat.items())) if hunks else ''
    if digest and audio_files:checked[digest].append(name)
    same_dir=name.rpartition('/')[0]+'/'
    evidence=[p.rsplit('/',1)[1] for p in lists[1] if p.startswith(same_dir) and p.rsplit('/',1)[0]+'/'==same_dir
        and (p.endswith('.md') or p.endswith('.json') or p.endswith('.jsonl'))]
    fwd,rev=context.get(name,('',''))
    rows.append(dict(path=name,commits=';'.join(sorted(revs)),blob=oid,sha256=hashlib.sha256(raw).hexdigest(),
                     work_family=';'.join(family),playback=bool(audio_files),parsed=bool(hunks),
                     targets=';'.join(files),hunks=len(hunks),delta_sha256=digest,
                     prior_forward_context=fwd,prior_reverse_context=rev,
                     nearby_evidence=';'.join(evidence[:10]),
                     evidence_grade='inventory_only'))
obj.stdin.close();assert obj.wait()==0
groups={h:len(set(p)) for h,p in checked.items() if len(set(p))>1}
for r in rows:r['duplicate_path_count']=groups.get(r['delta_sha256'],1)
summary=dict(source=source,draft=draft,source_tracked=sum(source in v for v in pointer.values()),
             draft_tracked=sum(draft in v for v in pointer.values()),
             unique_paths=len({r['path'] for r in rows}),unique_path_versions=len(rows),
             playback_path_versions=sum(r['playback'] for r in rows),
             unparsed=[r['path'] for r in rows if not r['parsed']],exact_playback_duplicate_groups=len(groups),
             family_path_versions=dict(sorted(Counter(k for r in rows for k in r['work_family'].split(';')).items())))
with open('whole-firmware-archive-index.tsv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');w.writeheader();w.writerows(rows)
print(json.dumps(summary,indent=2))
