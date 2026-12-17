"""Cross actual permission dispatch with exhausted inference and measure paired offline time."""
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter_ns
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import decisions
from structure import TARGET
import trials as v

def observe(a,key,steps,mode):
    seen=[]
    fn=a.Heron.message_evidence
    def after(q,*args):
        fn(q,*args)
        if mode=='spent':
            q.cost=0.048855
        if mode=='disabled':
            q.no_credit=True
        seen.append((q,q.calls))
    with patch.object(a.Heron,'message_evidence',after):
        r=decisions.inspect_case(a,key,steps)
    (q,previous),=seen
    assert q.finished and not q.overrun and q.pending_us==0 and q.msg_used==1
    assert q.calls==r['requests'] and q.left()>=0 and q.cost<=0.048855
    if mode!='normal':
        assert previous==q.calls
    return dict(paid=r['purchased'],contacts=q.msg_used,requests=q.calls,
                later=q.calls-previous,cost_micros=round(q.cost*1e6),left=q.left())

def run(folder):
    arms={arm:decisions.fixture.load(v.write(arm,folder)) for arm in ('v6',TARGET)}
    probes=('ordinary','existing_exact','cancelled','strict_equal','changed_terms',
            'cheaper_than_ceiling','only_one','receipt_waived')
    results={}
    for mode in ('normal','spent','disabled'):
        changes=[]
        output={}
        for arm,a in arms.items():
            rows={key+'/'+str(n):observe(a,key,n,mode) for n in (3,4,8) for key in probes}
            if arm=='v6':
                old=rows
            else:
                changes=[k for k in rows if rows[k]!=old[k]]
                for k in changes:
                    assert not k.endswith('/3') and rows[k]['paid'] and not old[k]['paid']
                    assert rows[k]['requests']<=old[k]['requests']
            output[arm]=dict(episodes=len(rows),requests=sum(r['requests'] for r in rows.values()),
                post_answer_calls=sum(r['later'] for r in rows.values()),contacts=sum(r['contacts'] for r in rows.values()),
                paid=sum(r['paid'] for r in rows.values()),peak_micros=max(r['cost_micros'] for r in rows.values()))
        results[mode]=dict(arms=output,changed=changes)
    deltas=[]
    for i in range(7):
        sample={}
        for arm in (list(arms) if i%2 else list(reversed(arms))):
            start=perf_counter_ns()
            for key in probes:
                decisions.inspect_case(arms[arm],key,8)
            sample[arm]=(perf_counter_ns()-start)/1e6/len(probes)
        deltas.append(round(sample[TARGET]-sample['v6'],4))
    return dict(sha256=arms[TARGET].source_digest,results=results,paired_mean_delta_ms_per_case=deltas,
                median_ms=median(deltas),needs_review=median(deltas)>20)

if __name__=='__main__':
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        print(json.dumps(run(Path(folder)),sort_keys=True,indent=2))
