"""Bind the focused SINGLE assessment without changing prior evidence."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent
ROOT=P.parents[2]
def bind(p):
 b=p.read_bytes();return {'path':str(p.relative_to(ROOT)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
report={'status':'assessment_only','episodes':{},'miner_exceptions':{},'all_tracked_originals_unchanged':True,'current_mode_stdout_equal':{},'reply_counts':{},'bound_results':[]}
for mode in ['source','artifact','v9']:
 results=sorted(P.glob(mode+'-*.result.json'))
 report['episodes'][mode]=0;report['miner_exceptions'][mode]=0
 for path in results:
  result=json.loads(path.read_text());assert result['changed_originals']==[]
  report['episodes'][mode]+=result['episodes']
  for output in result['outputs']:
   assert bind(ROOT/output['path'])==output
  report['bound_results'].append(bind(path))
  rows=[json.loads(line)for line in path.with_name(path.name.replace('.result.json','.jsonl')).read_text().splitlines()]
  report['miner_exceptions'][mode]+=sum(row['exception'] is not None for row in rows)
 rows=[json.loads(line)for line in (P/(mode+'-r14_s1_heldout_replies.jsonl')).read_text().splitlines()]
 groups={}
 for m in range(3):
  block=rows[m*60:(m+1)*60];slots={}
  for slot in range(2):
   a,b,c=block[slot:24:2],block[24+slot:48:2],block[48+slot:60:2]
   slots['S'+str(slot)]={'approvals_direct':sum(x['outcome']=='BUY w1' and x['questions']==1 for x in a),'approvals_eventual':sum(x['outcome']=='BUY w1' for x in a),'condition_purchases':sum(x['outcome'].startswith('BUY')for x in b),'refusal_alternative_purchases':sum(x['outcome']=='BUY w2'for x in c),'refusal_withdrawal_questions':sum(any(q.startswith('Do you withdraw')for q in x['messages'])for x in c)}
  groups[['legacy','typed','neutral_mislabel'][m]]=slots
 report['reply_counts'][mode]=groups
for stem in ['r14_s1_heldout_replies','r14_s2_heldout_budget','r14_s3_heldout_property','r14_s4_dishonest_labels','r14_s5_property_isolate','followup_controls']:
 report['current_mode_stdout_equal'][stem]=(P/('source-'+stem+'.out')).read_bytes()==(P/('artifact-'+stem+'.out')).read_bytes()
assert all(report['current_mode_stdout_equal'].values())
report['total_episodes']=sum(report['episodes'].values());assert report['total_episodes']==1640
report['assessment']=bind(P.parent/'single.md')
report['scripts']=[bind(P/'replay.py'),bind(P/'followup_controls.py'),bind(Path(__file__).resolve())]
with (P/'summary.json').open('x')as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps({'episodes':report['episodes'],'total':report['total_episodes'],'all_originals_unchanged':True,'stdout_parity':True,'exceptions':report['miner_exceptions']}))
