#!/usr/bin/env python3
"""Inventory exact matrix definitions, never promote labels to native activity."""
import argparse, ast, hashlib, json
from collections import Counter, defaultdict
from pathlib import Path

def cohort_names(text):
    for statement in ast.parse(text).body:
        if isinstance(statement, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == 'COHORT'
            for target in statement.targets
        ):
            return ast.literal_eval(statement.value)
    raise ValueError('no literal COHORT found')

def audit(rows, comparator_names):
    groups = defaultdict(dict)
    for row in rows:
        case, model = row['case'], row['model']
        if model in groups[case]:
            raise ValueError(f'duplicate case/model: {case}/{model}')
        groups[case][model] = {k:v for k,v in row.items() if k != 'model'}
    for case, boards in groups.items():
        if set(boards) != {'elite', 'pro'}:
            raise ValueError(f'requires both boards: {case}')
        if boards['pro'] != boards['elite']:
            raise ValueError(f'board fixtures disagree: {case}')
    selected = list(comparator_names)
    if len(set(selected)) != len(selected):
        raise ValueError('duplicate comparator recipe')
    unknown = set(selected) - groups.keys()
    if unknown:
        raise ValueError(f'unknown comparator recipes: {sorted(unknown)}')
    recipes = {case: pair['pro'] for case,pair in groups.items()}
    def shape(population):
        return dict(sorted(Counter(f"{row['duration_ms']}ms/+{row['phase_ms']}ms"
                                   for row in population).items()))
    return dict(
        release_rows=len(rows), paired_recipes=len(groups),
        comparator_rows=2*len(selected), comparator_recipes=len(selected),
        release_rows_by_duration_phase=shape(rows),
        comparator_rows_by_duration_phase=shape(recipes[k] for k in selected for _ in range(2)),
        recipe_labels_not_activation=dict(sorted(Counter(r['mode'] for r in rows).items())),
        labeled_authored_cases=sorted(k for k,r in recipes.items() if 'authored arp' in r['mode'].lower()),
        long_cases=sorted(k for k,r in recipes.items() if r['duration_ms'] > 8500),
        native_activity_verified=False, certifies_release=False,
    )

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('comparator',type=Path)
    args=p.parse_args()
    originals=[f.read_bytes() for f in (args.manifest,args.comparator)]
    got=audit(json.loads(originals[0]),cohort_names(originals[1].decode()))
    got['input_sha256']=[hashlib.sha256(raw).hexdigest() for raw in originals]
    print(json.dumps(got,sort_keys=True,indent=2))

if __name__=='__main__':
    main()
