from pathlib import Path
import runpy,sys,json,hashlib,time,collections
F=Path('forks/fork_2').resolve()
source=F/'agent.py'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926'
L=runpy.run_path(str(F/'checks/lead_allocation.py'),run_name='lib')
Q=runpy.run_path(str(F/'checks/v23_choice.py'),run_name='lib')
FX=Q['F']
material=L['KP'].Material(Path('../../harvest/practice-world-2026-12-11/extracted'))
records=collections.defaultdict(list)
for p in sorted(F.glob('eval/probe0[34]-planner-*-13/results.jsonl')):
 for r in map(json.loads,p.read_text().splitlines()):records[r['task']].append(r['recorded'])
m,c=FX['load'](str(source))
from types import SimpleNamespace
import concurrent.futures
from collections import Counter
import os
target='t-6fd2a792df'
assert len(records)==13 and all(len(rs)==4 for rs in records.values())
assert not hasattr(m,'max')
def make_probe(arm,instances):
    def make_episode(*a,**kw):
        ep=m.Loom(*a,**kw)
        instances.append(ep)
        ask=ep.ask_next
        def ask_next(*args,**kwargs):
            if arm=='trim_all' and ep.msg_used >= 2:
                return []
            if arm=='trim_chosen' and ep.chosen:
                return []
            if arm=='trim_chosen2' and ep.chosen and ep.msg_used >= 2:
                return []
            return ask(*args,**kwargs)
        if arm.startswith('trim'):
            ep.ask_next=ask_next
        return ep
    return SimpleNamespace(Loom=make_episode)
def ranking(*a,**kw):
    key=kw.get('key')
    if key and getattr(key,'__qualname__','').endswith('offer_choices.<locals>.rank'):
        fields=a[0]
        def adjusted(k):
            old=key(k)
            return (*old[:3],len(fields[k]),len(set(fields[k].values())),*old[3:])
        return max(fields,key=adjusted)
    return max(*a,**kw)
def run(job):
    arm,task=job
    if arm=='coverage':m.max=ranking
    elif hasattr(m,'max'):del m.max
    probes=[]
    test=make_probe(arm,probes)
    stats=[]
    world='practice' if task in L['KP'].PRACTICE_POINT_TASKS else 'qualifying'
    for index,r in enumerate(records[task],1):
        for seed in range(1 if world=='practice' else 40):
            row=L['run_one'](test,material,r,task,seed,'built',8)
            assert not row['error'] and not row['over'] and len(probes)==1
            ep=probes.pop()
            stats.append(dict(arm=arm,world=world,task=task,record=index,seed=seed,points=row['points'],
                chosen=int(bool(ep.chosen)),reveals=row['revealed'],contacts=len(row['sent']),
                captured=int(task==target and 'pack type: single' in ep.items[0].told),
                head=row['sent'][0][0][:50] if task==target else ''))
    return stats
if __name__=='__main__':
    arms=['built','trim_all','trim_chosen','trim_chosen2','coverage']
    tasks=[target]+[t for t in records if t!=target]
    jobs=[(arm,task) for task in tasks for arm in (arms if task==target else arms[:2])]
    with concurrent.futures.ProcessPoolExecutor(5) as pool:
        rows=[]
        for (arm,task),result in zip(jobs,pool.map(run,jobs)):
            rows.extend(result)
            print(json.dumps(dict(arm=arm,task=task,counts={k:sum(r[k] for r in result) for k in ('points','reveals','contacts','captured','chosen')},head=result[0]['head'])),flush=True)
    by={(r['arm'],r['task'],r['record'],r['seed']):r for r in rows}
    for arm in arms:
        for group in ('practice','qualifying','choice'):
            if arm not in arms[:2] and group!='choice':continue
            summary=Counter()
            for r in rows:
                if r['arm']!=arm or not (r['world']==group or (group=='choice' and r['task']==target)):continue
                ctrl=by['built',r['task'],r['record'],r['seed']]
                summary.update(runs=1,loss=int(r['reveals']<ctrl['reveals']),gain=int(r['reveals']>ctrl['reveals']),
                               **{k:r[k] for k in ('points','reveals','contacts','captured','chosen')})
            print(json.dumps(dict(arm=arm,group=group,counts=summary)),flush=True)
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926'
