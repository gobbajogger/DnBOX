#!/usr/bin/env python3
"""Inventory archived playback patches, exact duplicate deltas, and shared hunks.

A shared digest is a code-delta fact, not a proof of semantic equivalence,
native activation, or a performance result.
"""
import argparse, csv, hashlib, json, re
from collections import defaultdict, Counter
from pathlib import Path
MACRO=re.compile(r'\b(?:DNBOX_[A-Z][A-Z_0-9]+|X0X_[A-Z][A-Z_0-9]+)\b')
CEXT={'.c','.h','.inc','.s','.S','.ld','.py','.sh'}
ELIGIBLE=re.compile(r'^(firmware/(src/(dsp|app)|hal|loader|ld)(/|$)|experiments/(original_synth|wobble)/|tools/(build|fm1pkg_make)\.py$|docs/engineering-delivery/.*flags\.txt$)')
AUDIO_APP=re.compile(r'(engine|audio|main_fm1|original|midi|seq|ble|plat|s1c|break|master|fxbus|runtime|perf|input|ui|project|usb)')
def clean_path(value):
    s=value.partition('\t')[0].strip().strip('"')
    if s.startswith(('a/','b/')):s=s[2:]
    # A few earlier diffs recorded the disposable checkout prefix.
    mat=re.search(r'(?:^|/)(firmware/|experiments/(?:original_synth|wobble)/|tools/|docs/engineering-delivery/)',s)
    return s[mat.start(1):] if mat else s
def is_audio(path):
    if not ELIGIBLE.search(path):return False
    if path.startswith('firmware/src/app/'): return bool(AUDIO_APP.search(path))
    return True
def parse(raw):
    sections=[];target=None;previous=None;part=None;prev_plus=False
    for ln in raw.splitlines():
        if ln.startswith('--- '):
            previous=clean_path(ln[4:]);part=None;prev_plus=False
            continue
        if ln.startswith('+++ '):
            target=clean_path(ln[4:]);part=None;prev_plus=False
            if target=='/dev/null':target=previous
            continue
        if ln.startswith('@\u0040 '):
            part={'path':target,'context':ln.rsplit('@\u0040',1)[-1].strip(),'delta':[],'blocks':[]}
            sections.append(part);prev_plus=False;continue
        if ln.startswith('diff --git '):
            target=None;previous=None;part=None;prev_plus=False;continue
        if part is None:continue
        if ln.startswith('+'):
            if not prev_plus:
                part['blocks'].append([])
            part['blocks'][-1].append(ln[1:])
        prev_plus=ln.startswith('+')
        if ln.startswith(('+','-')) and ln[:4] not in ('--- ','+++ '):
            part['delta'].append(ln)
    return [s for s in sections if s['path'] and s['delta']]
def key(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def signal(lines):
    return sum(bool(re.search(r'[a-zA-Z0-9_]',l.strip())) and not l.lstrip().startswith(('*','//','/*','#endif','#else')) for l in lines)
def targets(paths):
    tags=set()
    for path in paths:
        if 's1c' in path:tags.add('synth-voice-and-wet')
        elif 'drum808' in path:tags.add('808')
        elif 'drum909' in path:tags.add('909')
        elif re.search('break',path,re.I):tags.add('BREAK')
        elif 'original_synth' in path or 'chicago' in path:tags.add('original-engine')
        elif re.search('master|fxbus',path):tags.add('master-and-global-fx')
        elif re.search(r'hal/|/ld/|build\.py|\.ld$',path):tags.add('native-layout-and-platform')
        elif re.search('engine|seq|main_fm1',path):tags.add('realtime-scheduling')
        else:tags.add('other-playback')
    return sorted(tags)
def solve(root,src,flagpath):
    requested=list(dict.fromkeys(re.findall(r'-D(\w+)=1',flagpath.read_text())))
    refs=defaultdict(list)
    for t in (src/'firmware', src/'experiments'/'original_synth', src/'experiments'/'wobble'):
        for p in t.rglob('*'):
            if p.suffix not in CEXT:continue
            for n in set(MACRO.findall(p.read_text(errors='replace'))).intersection(requested):
                refs[n].append(p.relative_to(src).as_posix())
    sfiles={}; entries=[]; digests=defaultdict(list); chunks=defaultdict(list); overlap=defaultdict(list)
    unparsed=[]; archive=[]
    for p in sorted(root.rglob('*')):
        if p.suffix.lower() not in ('.patch','.diff'):continue
        raw=p.read_text(errors='replace'); rel=p.relative_to(root).as_posix(); archive.append(rel)
        h=parse(raw)
        if not h:
            unparsed.append(rel); continue
        audio=[a for a in h if is_audio(a['path'])]
        if not audio:continue
        files=sorted({a['path'] for a in audio})
        flat=defaultdict(list)
        for a in h:flat[a['path']].extend(a['delta'])
        whole=key(sorted(flat.items()))
        sigs=[]; present=[]; flags=set()
        for a in audio:
            added=[ln[1:] for ln in a['delta'] if ln.startswith('+')]
            flags.update(MACRO.findall('\n'.join(added)))
            sig=key((a['path'],a['delta']))
            if signal(added)>=2 and len(a['delta'])>=5:
                sigs.append(sig); chunks[sig].append(rel)
            for block in a['blocks']:
                if signal(block)<3:continue
                if a['path'] not in sfiles:
                    t=src/a['path'];sfiles[a['path']]=t.read_text(errors='replace') if t.is_file() else None
                if sfiles[a['path']] is not None:present.append('\n'.join(block) in sfiles[a['path']])
            ctx=a['context']
            m=re.search(r'\b(\w+)\s*\(',ctx)
            if m and m[1] not in {'if','while','for','switch','defined','__attribute__','assert','sizeof'}:
                overlap[(a['path'],m[1])].append(rel)
        digests[whole].append(rel)
        entries.append(dict(patch=rel,codes=files,work_families=targets(files),hunks=len(audio),
                            added_macro_mentions=sorted(flags),digest=whole,shared_hunk_ids=sorted(set(sigs)),
                            substantial_added_source_blocks_checked=len(present),literal_blocks_found=sum(present)))
    exact=[dict(hash=k,patches=sorted(set(v))) for k,v in sorted(digests.items()) if len(set(v))>1]
    dup_sets={tuple(x['patches']) for x in exact}
    patterns=defaultdict(list)
    for k,v in chunks.items():
        group=tuple(sorted(set(v)))
        if len(group)>1 and group not in dup_sets: patterns[group].append(k)
    shared=[dict(patches=list(ps),hunk_ids=sorted(h)) for ps,h in sorted(patterns.items())]
    context=[dict(path=k[0],function=k[1],patches=sorted(set(v))) for k,v in sorted(overlap.items()) if len(set(v))>1]
    return dict(patches_seen=len(archive),unparsed=unparsed,playback_patches=len(entries),
          exact_duplicate_groups=exact,shared_code_hunk_groups=shared,possible_conflicts_by_function=context,
          referenced_flags={n:sorted(refs[n]) for n in requested if refs[n]},
          missing_flag_implementations=[n for n in requested if not refs[n]],records=entries)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('archive',type=Path);a.add_argument('source',type=Path);a.add_argument('flags',type=Path)
    a.add_argument('--csv',type=Path);a=a.parse_args()
    z=solve(a.archive,a.source,a.flags)
    if a.csv:
        with a.csv.open('w',newline='') as f:
            w=csv.writer(f);w.writerow(['patch','work families','source targets','hunks','macro mentions','delta SHA-256','literal source blocks found','literal blocks inspected'])
            for x in z['records']:
                w.writerow([x['patch'],'; '.join(x['work_families']),'; '.join(x['codes']),x['hunks'],
                            '; '.join(x['added_macro_mentions']),x['digest'],x['literal_blocks_found'],x['substantial_added_source_blocks_checked']])
    print(json.dumps(z,indent=2))
