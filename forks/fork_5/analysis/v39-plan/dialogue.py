"""Read the public logs locally. Never link episodes in a running agent."""
import csv, json, lzma, sys, re, io, contextlib
from collections import Counter, defaultdict
from pathlib import Path
out=Path(__file__).resolve().parent
repo=out.parents[3]
archive=Path(sys.argv[1]).resolve()
# The handoff repeatedly compiles catalog literals for each turn. Reuse those patterns.
re._MAXCACHE=100000
sys.path.insert(0,str(archive/'iso/problems/work'))
with contextlib.redirect_stdout(io.StringIO()):
    from stability import cls,need,sig,relation
def logs(n):
    if n==59:
        for p in sorted((archive/'official/r59/feedback').glob('*.json')):
            yield json.loads(p.read_bytes())
        return
    with lzma.open(repo/('notes/race52-57-main-Codex/source/race57.jsonl.xz' if n==57 else 'winners/research/race58-2026-12-19/feedback.jsonl.xz'),'rt') as f:
        for line in f:
            if line.strip():
                row=json.loads(line)
                yield row.get('body',row)
def write(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
rows=[]
for n in (57,58,59):
    for ep,o in enumerate(logs(n)):
        world=o['family']
        for s in o['interaction']:
            if not s.get('shopper_message'):continue
            q=s.get('message')
            a=s['shopper_message'].strip()
            assert isinstance(q,str) and q
            label=cls(a)
            field=scope=val=op=''
            if label=='disclosure':
                field,scope=need((n,world),a)
                op=relation(a)
                val=sig((n,world),field,a)
            rows.append(dict(race=n,world=world,task=o['task_id'],episode=ep,step=s['step_index'],question=q,reply=a,label=label,field=field,scope=scope,relation=op,value=val))
def group(rs,*keys):
    d=defaultdict(list)
    for r in rs:d[tuple(r[k] for k in keys)].append(r)
    return list(d.values())
def multi(g,k):
    return len({r[k] for r in g})>1
def stable(g):
    return all(r['label']=='disclosure' and r['field'] and r['value'] and '?' not in r['value'] for r in g) and all(not multi(g,k) for k in ('scope','field','relation','value'))
def report(rs,name):
    eq=[g for g in group(rs,'race','task','question') if len(g)>1]
    varied=[g for g in eq if multi(g,'reply')]
    ep=[g for g in group(rs,'race','episode','question') if len(g)>1]
    pairs=group([r for r in rs if r['label']=='disclosure'],'race','task','field')
    repeated=[g for g in pairs if len(g)>1]
    same=[g for g in repeated if stable(g)]
    sameep=[g for g in group([r for r in rs if r['label']=='disclosure'],'race','episode','field') if len(g)>1 and stable(g)]
    return dict(sample=name,replies=len(rs),unique_text=len(set(r['reply'] for r in rs)),**{k:sum(r['label']==k for r in rs) for k in ('confused','one_at_a_time','indifferent','ack','disclosure')},
        same_task_exact_question=len(eq),changed_answer=len(varied),changed_class=sum(multi(g,'label') for g in varied),
        same_class_diff_wording=sum(not multi(g,'label') for g in varied),stable_disclosures_on_exact=sum(stable(g) for g in varied),
        within_episode_repeat=len(ep),within_episode_changed=sum(multi(g,'reply') for g in ep),
        disclosed_task_fields=len(pairs),repeated_field=len(repeated),stable_parsed=len(same),
        stable_diff_reply=sum(multi(g,'reply') for g in same),stable_diff_question=sum(multi(g,'question') for g in same),
        stable_both_diff=sum(multi(g,'reply') and multi(g,'question') for g in same),
        stable_within_episode=len(sameep),stable_changed_reply_within=sum(multi(g,'reply') for g in sameep))
stats=[report(rs,rs[0]['world']) for rs in group(rows,'world')]+[report(rs,rs[0]['race']) for rs in group(rows,'race')]+[report(rows,'all')]
write('dialogue.csv',stats)
assert [s['replies'] for s in stats[-4:-1]]==[504,2077,417]
# Compact indices permit inspection without copying public conversation histories.
indices=[]
for unit,cols,source in [('exact',['race','task','question'],rows),('episode',['race','episode','question'],rows),('disclosed',['race','task','field'],[r for r in rows if r['label']=='disclosure'])]:
    for g in group(source,*cols):
        if len(g)<2:continue
        r=g[0]
        indices.append(dict(unit=unit,race=r['race'],task=r['task'],turns=' '.join(str(i['episode'])+'.'+str(i['step']) for i in g),questions=len(set(i['question'] for i in g)),replies=len(set(i['reply'] for i in g)),classes=' '.join(sorted(set(i['label'] for i in g))),stable=int(stable(g))))
write('pairs.csv',indices)
print(stats[-1])
