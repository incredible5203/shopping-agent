"""Reproduce the v7 choice admission review using local inputs and disposable copies."""
from concurrent.futures import ProcessPoolExecutor
import inspect
import json
from pathlib import Path
import runpy
import sys
import tempfile
import textwrap
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'probe.py'))
old=P['prior']
t=P['trial']
sys.path.insert(0,str(HERE.parent))
import trials

ARMS=('v6','rotate','pin','bounded','roles','approval','C','fallback','early','sequence')
BOUNDED=r"""labels=[m[1]]
                if self.lanes.get(n) and not self.brief.get('ask_first') and len(self.items)==1 and re.fullmatch(r'ask (?:the shopper|me) what (?:is needed|they need|you need)(?: before choosing(?: products)?)?\.?',t,re.I) and re.fullmatch(r'(?:buy|order) (?:one|a|an) '+re.escape(self.items[0].name)+r'[.!] ask me what you need(?: and I will answer)?[.!] (?:'+ORDER_PERMISSION+r' )?you may send \d+ messages?[.!]?',self.request,re.I):
                    labels=[p.setdefault('_topic',self.lanes[n][0])]"""


def source(arm):
    s=trials.space()
    if arm=='v6':
        return trials.control()
    if arm in ('pin','rotate'):
        return old['trial'].apply(s,'R' if arm=='pin' else 'U')
    if arm=='bounded':
        return trials.once(s,"labels=[m[1]]",BOUNDED)
    if arm=='roles':
        return t['alternative'](s,approval=True,envelope=False)
    if arm=='approval':
        return t['alternative'](s,approval=True)
    if arm=='C':
        return t['apply'](s)
    if arm=='sequence':
        return t['sequence'](s)
    assert arm in ('fallback','early')
    return t['alternative'](s,**{arm:True})


def run(arm):
    src=source(arm)
    info=trials.info(src)
    assert info['usable']>=0
    with tempfile.TemporaryDirectory(dir=P['D']) as d:
        path=Path(d)/'agent.py'
        path.write_text(src)
        a=old['load'](path)
        assert info['sha256']==a.source_digest
        rows=old['suite'](a)
        state=old['state_controls'](a)
        tests=P['supplemental'](a)
        stale=P['stale'](a)
        assert len(rows)==29 and len(state)==13 and len(tests)==71
        return info, rows, state, tests, stale


def reference():
    # The v0 terminal counter predates the final reconciliation. Its calls
    # are counted by the proxy. The saved v0 agent and shop remain unchanged.
    path=P['FORK']/'agent_v0.py'
    a=old['load'](path)
    assert a.source_digest==trials.V0
    shop=P['Shop']
    source=textwrap.dedent(inspect.getsource(shop.run))
    original="assert not end['overrun'] and end['calls'] == len(self.requests)"
    source=trials.once(source,original,"assert 'overrun' not in end and end['calls']+1==len(self.requests)")
    ns=dict(shop.run.__globals__)
    exec(compile(source,'offline_v0_telemetry','exec'),ns)
    with patch.object(shop,'run',ns['run']):
        return old['suite'](a)


def stats(base,group):
    assert group.keys()==base.keys()
    def cases(test):
        return [k for k,r in group.items() if test(r,base[k])]
    def changed(field):
        return cases(lambda r,b:r[field]!=b[field])
    extra=cases(lambda r,b:r['requests']>b['requests'])
    return dict(records=len(group),graded=sum(r['pass'] is not None for r in group.values()),
                passed=sum(r['pass'] is True for r in group.values()),
                gains=cases(lambda r,b:r['pass'] is True and b['pass'] is False),
                losses=cases(lambda r,b:r['pass'] is False and b['pass'] is True),
                unsafe=cases(lambda r,b:r['unsafe']), order_changes=changed('bought'),
                changed_contacts=cases(lambda r,b:sum(c[0]=='ask' for c in r['wire'])!=sum(c[0]=='ask' for c in b['wire'])),
                changed_actions=changed('wire'), changed_completions=changed('finished'),
                actions=sum(len(r['wire']) for r in group.values()),orders=sum(r['bought'] for r in group.values()),
                requests=sum(r['requests'] for r in group.values()),usd=round(sum(r['usd'] for r in group.values()),7),
                more_requests={k:group[k]['requests']-base[k]['requests'] for k in extra},
                digest=P['DIGEST'](group))


def main():
    assert __debug__
    P['D'].mkdir(exist_ok=True,parents=True)
    trials.control()
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs={k:pool.submit(run,k) for k in ARMS}
        v0=reference()
        _,public,controls,supplemental,_=jobs['v6'].result()
        out=dict(reference=dict(commit=trials.BUILD,sha256=trials.PIN,hero=trials.V0),
                 v0_to_v6=stats(v0,public), arms={})
        for name,future in jobs.items():
            info,rows,state,tests,stale=future.result()
            main=stats(public,rows)
            report=dict(**info,public=main,states=dict(n=len(state),unchanged=state==controls,digest=P['DIGEST'](state)),
                        supplemental=stats(supplemental,tests),stale=stale)
            if name in ('v6','approval','C','sequence'):
                # Preserve all four lost valid purchases, the withheld case and phase counts.
                keys=['generic','generic_value','generic_one_at_a_time','generic_approval','generic_unclear']
                report['details']={k:{'wire':rows[k]['wire'],'requests':rows[k]['phases'],
                                     'blocked':rows[k]['blocked'],'unsafe':rows[k]['unsafe']} for k in keys}
                report['receipt_paths']={k:{'actions':[a for a,_ in r['wire']], 'phases':r['phases']}
                                         for k,r in tests.items() if k.startswith('receipts/') or k.startswith('order/')}
                report['adverse_requests']=sum(r['requests'] for k,r in tests.items() if not k.startswith('limits/'))
                report['adverse_changes']=sum(r['wire']!=supplemental[k]['wire'] for k,r in tests.items()
                                                  if not k.startswith('limits/'))
                report['cart_changes']=[k for k,r in tests.items() if any(a=='set_quantity' for a,_ in r['wire'])
                                        and not any(a=='set_quantity' for a,_ in supplemental[k]['wire'])]
            out['arms'][name]=report
            print(name,main['passed'],len(main['losses']),len(report['supplemental']['unsafe']),
                  report['stale']['1']['next_attempt'],file=sys.stderr,flush=True)
    assert len(out['v0_to_v6']['gains'])==16 and len(out['v0_to_v6']['losses'])==4
    m=out['arms']
    assert m['pin']['public']['losses']==['generic_explicit','generic_require']
    assert len(m['bounded']['supplemental']['unsafe'])==39
    for name in ('C','sequence'):
        assert m[name]['public']['gains']==['generic','generic_one_at_a_time']
        assert m[name]['states']['unchanged'] and not m[name]['public']['losses']
        assert not m[name]['supplemental']['unsafe']
    assert m['C']['stale']['1']['next_attempt']=='set_quantity'
    assert m['sequence']['stale']==m['v6']['stale']
    return out


if __name__=='__main__':
    data=main()
    target=HERE/'comparison.json'
    if sys.argv[1:]==['--verify']:
        assert data==json.loads(target.read_text())
    else:
        assert not sys.argv[1:]
        target.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
