import json,sys,math
from pathlib import Path
lines=[json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]
meta,*rows=lines
assert len(rows)==906==meta['count']==meta['source_bank_rows']
assert [r['id'] for r in rows]==list(range(906))
assert 'error' not in rows[0] and not any('error' in r for r in rows)
print(json.dumps({
  'scope':meta['scope'],'inputs':meta['inputs'],'identity_sha256':meta['identity_sha256'],
  'count':len(rows),'exact_pcm':sum(r['ref_sha256']==r['trial_sha256'] for r in rows),
  'whole_level_both_within_1_db':sum(max(map(abs,r['metrics']['whole']['level_db']))<=1 for r in rows),
  'whole_null_both_under_minus_20_dbr':sum(max(r['metrics']['whole']['residual_dbr'])<=-20 for r in rows),
  'whole_null_both_under_minus_40_dbr':sum(max(r['metrics']['whole']['residual_dbr'])<=-40 for r in rows),
  'tail_holdouts':[r for r in rows if r['id'] in (62,113,369)],
  'largest_residual_cases':[{k:r[k] for k in ('id','label','metrics')} for r in sorted(rows,key=lambda r:max(r['metrics']['whole']['residual_dbr']),reverse=True)[:5]],
}, indent=2,allow_nan=False))
