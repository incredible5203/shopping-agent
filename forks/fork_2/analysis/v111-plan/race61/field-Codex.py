"""Reconcile local Suite 160 records and expose question and outcome denominators."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, json, re, lzma, hashlib, sys, runpy
N=Path(__file__).resolve().parent
R=N.parents[4]/'winners/research/race61-2026-12-22'
O=Path(sys.argv[1])
O.mkdir(exist_ok=True,parents=True)
def write(name,rows):
    with (O/(name+'-Codex.tsv')).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
def read(name):
    with (R/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

check=runpy.run_path(str(R/'verify_readers.py'))
check['verify_results']()
assert check['probe']()==[tuple(r.values()) for r in read('probe_results')]
tasks={r['no']:r for r in read('tasks')}
episodes=read('episodes')
with lzma.open(R/'results.csv.xz','rt') as f:field=list(csv.DictReader(f))
versions=defaultdict(list)
for r in field:versions[r['version_id']].append(r)
programs=[]
for run in versions.values():
    a=run[0]
    if a['name'] in ('kite','train') or a['raw_rank']=='1':
        programs.append(dict(name=a['name'],version=a['version'],rank=int(a['raw_rank']),score=a['raw_score'],passed=sum(int(r['paid_reward']) for r in run),attempts=len(run)))
# Label only the 27 non-value responses actually observed in train, preserving the key.
unmarked=sorted({r['reply'+k] for r in episodes if r['run'][0]=='T' for k in '12'
                 if r['reply'+k] and r['reply'+k] not in r['reply_with_specific_value'].split(' | ')})
assert len(unmarked)==27
codes={s:'open' if j in (0,5,8,9,15,17,21) else 'split' if j in (1,3,10,12,13,18,19,24,25,26) else 'rephrase' for j,s in enumerate(unmarked)}
write('coding',[dict(id=j,label=codes[s],reply=s)for j,s in enumerate(unmarked)])
def norm(s):return ' '.join(re.findall('[a-z0-9]+',s.lower().replace('colour','color')))
questions=[]
buckets=defaultdict(Counter)
panels=defaultdict(Counter)
coverage=defaultdict(Counter)
bytask=[]
for r in episodes:
    g=r['run'][0]
    t=tasks[r['no']]
    hit=r['verdict']=='passed'
    value=bool(r['reply_with_specific_value'])
    match=r['matches_reference_cart']=='1'
    tags=[]; ranks=[]
    for k in '12':
        q,ans=r['question'+k],r['reply'+k]
        if not q:continue
        specific=bool(ans) and ans in r['reply_with_specific_value'].split(' | ')
        label='value' if specific else codes.get(ans,'uncoded')
        head,sep,owner=q.partition(' would you like for the ')
        fields=re.split(r', | or ',head.removeprefix('What ')) if sep and head.startswith('What ') else []
        form=('list' if len(fields)>1 else 'single') if fields else 'other'
        pos=next((i+1 for i,f in enumerate(fields) if t['property'] and norm(f)==norm(t['property'])),0)
        tags.append(label);ranks.append(pos)
        if g=='T':
            assert label!='uncoded'
            questions.append(dict(no=r['no'],run=r['run'],turn=k,form=form,head=head,owner=owner,reply=label,reference_key=t['property'],lexical_position=pos,verdict=r['verdict']))
        for key in (g,g+'/'+k,g+'/'+k+'/'+form,g+'/'+form):
            buckets[key].update([label])
    for key in dict.fromkeys([g,r['run'],g+'/'+t['observed_theme'],g+('/specific' if value else '/without'),g+('/matching' if match else '/different'),g+('/known' if t['property'] else '/unknown')]):
        panels[key].update([r['verdict']])
    if g in 'TKR':
        if t['property']:
            key='first' if 1 in ranks else 'later' if any(ranks) else 'absent'
            coverage[g+'/'+key].update(n=1,specific=value,passed=hit)
        if g=='T':
            bytask.append(dict(no=r['no'],run=r['run'],theme=t['observed_theme'],known_key=t['property'],key_positions=','.join(map(str,ranks)),replies='/'.join(tags),specific=int(value),change=int(bool(r['change'])),same_visible_cart=int(match),verdict=r['verdict'],end=r['end'],steps=r['steps'],url=r['url']))
assert len(questions)==344 and len(bytask)==180
write('questions',questions)
write('targets',bytask)
themes=defaultdict(Counter)
for t in tasks.values():
    themes[t['observed_theme']].update(tasks=1,field_pass=int(t['field_passes']),field_n=int(t['field_attempts']),known=bool(t['property']),no_pass=int(t['field_passes'])==0,train=int(t['train_passes']),kite=int(t['kite_passes']))
reactions=Counter(r['replies']for r in bytask)
data=dict(programs=sorted(programs,key=lambda x:x['rank']),themes=themes,forms=buckets,outcomes=panels,key_position=coverage,sequence=reactions,
          changes=Counter(r['verdict'] for r in bytask if r['change']),sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in R.iterdir() if p.is_file()and p.suffix in ('.csv','.xz','.py')})
(O/'field-Codex.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
for k in ('programs','themes','sequence','key_position','changes'):print(k,data[k])
print({k:v for k,v in buckets.items() if k.startswith('T')})
