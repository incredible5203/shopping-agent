"""Replay actual terminal arguments and count execution of the repaired selector branch."""
from collections import Counter
import inspect
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import v6_steps as steps
plan=steps.PLAN
import cross
reentry=runpy.run_path(str(plan/'notice/reentry.py'))
term=cross.term
w=cross.w
read=steps.read
baseline=steps.FORK/'agent_v5.py'


def trace(path):
    a=term['fresh'].load(path)
    assert Path(a.__file__).samefile(path)
    fn=a.Heron.quiet
    lines,first=inspect.getsourcelines(fn)
    point,=[first+i+1 for i,line in enumerate(lines) if 'self.cancelled' in line and 'self.buy_tool' in line]
    assert lines[point-first].strip()=='continue'
    hits=Counter()
    evidence=a.Heron.message_evidence
    text,start=inspect.getsourcelines(evidence)
    at,=[start+i for i,line in enumerate(text) if 'self.stop_key=' in line]
    def observe(code,lineno):
        if code is evidence.__code__ and lineno==at:
            hits['proof']+=1
        if code is fn.__code__ and lineno==point:
            hits['preserved']+=1
    calls=Counter()
    methods=[a.Heron.direct_order,a.Heron.unit_question,a.Heron.grants,evidence,fn]
    def enter(code,offset):
        calls[code.co_name]+=1
    mon=sys.monitoring
    tool=mon.COVERAGE_ID
    result={}
    mon.use_tool_id(tool,'v6 selector')
    try:
        mon.register_callback(tool,mon.events.LINE,observe)
        mon.register_callback(tool,mon.events.PY_START,enter)
        for method in methods:
            mask=mon.events.PY_START
            if method in (fn,evidence):
                mask |= mon.events.LINE
            mon.set_local_events(tool,method.__code__,mask)
        for label,answer in [('primary',{'reply':term['NO']}),('secondary',{'reply':term['YES'],'answer':term['NO']}),
                             ('buy',{'reply':term['YES']})]:
            for kind in ('text','enum'):
                hits.clear()
                calls.clear()
                case=term['entry'](a,term['ROUTES'][0],kind,answer,8)
                assert not case['unsafe']
                assert case['passed']==(kind=='enum' or label!='secondary')
                assert bool(hits['preserved'])==(kind=='text' and label=='primary')
                result[label+'/'+kind]=dict(case,method_calls=dict(calls),line=point,hits=hits['preserved'],proof=hits['proof'])
    finally:
        for method in methods:
            mon.set_local_events(tool,method.__code__,0)
        mon.register_callback(tool,mon.events.PY_START,None)
        mon.register_callback(tool,mon.events.LINE,None)
        mon.free_tool_id(tool)
    assert {m.__name__ for m in methods}=={name for row in result.values() for name in row['method_calls']}
    return result


def joint(path):
    a=w.load(path)
    assert Path(a.__file__).samefile(path)
    groups=cross.controls(a)
    notices=[cross.notice['one'](a,s) for s in cross.notice['cases']()]
    retry={s[0]+'/'+s[1]:reentry['probe'](a,s) for s in reentry['specs']()}
    return groups,notices,retry


def run(path):
    steps.actual(path)
    control=term['exercise'](baseline)
    candidate=term['exercise'](path)
    summaries={key:term['summarize'](rows,control[key]) for key,rows in candidate.items()}
    for key,score,gains in [('entries',48,8),('branches',65,0)]:
        row=summaries[key]
        assert row['passed']==score and len(row['gains'])==gains
        assert not any(row[k] for k in ('unsafe','losses','ungraded_changes','successful_wire_changes','more_requests'))
    b,old,prior=joint(baseline)
    g,notices,retry=joint(path)
    assert g==b and notices==old
    expect=read(plan/'cross.json')['arms']['Fs']
    groups={key:cross.summary(rows,b[key]) for key,rows in g.items()}
    for key,row in groups.items():
        assert all(expect[key][k]==v for k,v in row.items())
    notice=cross.notice['summary'](notices,old)
    assert notice==expect['notices']
    changed=[k for k in retry if prior[k]!=retry[k]]
    assert not changed
    assert all(not x['false_exit'] and not x['paid'] and not x['limits'] for x in retry.values())
    assert sum(x['ok'] for x in retry.values())==19
    counts={k:sum(r[k] for r in g['coupled'].values()) for k in ('valid','false_close','duplicate','paid')}
    calls=trace(path)
    for k,row in calls.items():
        label,kind=k.split('/')
        key='mode/'+kind+'/'+dict(primary='no',secondary='second',buy='yes')[label]+'/8'
        assert all(row[field]==v for field,v in candidate['entries'][key].items())
    steps.actual(path)
    return dict(sha256=steps.PIN,terminal=summaries,execution=calls,groups=groups,
                joint_outcomes=counts,notices=notice,reentry=dict(cases=len(retry),passed=19,changed=changed))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
