"""Re-use the registered R13 reader one body at a time for trace IDs and paired task counts."""
import contextlib, io, json, runpy, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readout import V, F3, atomic

raw, out, subject, ref=sys.argv[1:]
out=Path(out)
runs=json.loads((out/'runs.json').read_text())
index={r['eid']:r for r in runs}
script=V/'r13_readout.py'
sys.argv=[str(script),str(F3/'agent_v5.py'),raw,'__empty_selection__']
with contextlib.redirect_stdout(io.StringIO()):
    lib=runpy.run_path(str(script))
read=lib['read']
trace=[]
for who in [subject,ref]:
    for name,b in lib['episodes'](who):
        read.__globals__['episodes']=lambda _: [(name,b)]
        record=read(who)
        if record['trigger_runs'] or record['partial'] or record['price_first']:
            r=index[b['episode_result_id']]
            trace.append(dict(agent=name,eid=r['eid'],task=r['task'],world=r['world'],passed=r['passed'],end=r['term'],
                              writes=r['write_trace'],v1=record['trigger_runs'],held=record['held_declines'],
                              rewrites=record['rewrites'],partial=record['partial'],repeated=record['partial_repeated'],
                              masked=record['price_first']))
atomic(out/'review_r13.json',trace)
tasks={r['task'] for r in trace if r['v1']}
for a in [subject if subject in {x['agent'] for x in runs} else 'me',ref]:
    g=[r for r in runs if r['task'] in tasks and r['agent']==a]
    tr=[r for r in trace if r['agent']==a and r['v1']]
    print(a,'R13a held declines',sum(x['held'] for x in tr),'of',len(tr),'triggers' if tr else 'triggers, no opportunity')
    print(a,'on all',len(tasks),'triggered tasks',sum(x['passed'] for x in g),'of',len(g),'passed')
print('R13a/b/c details in review_r13.json')
