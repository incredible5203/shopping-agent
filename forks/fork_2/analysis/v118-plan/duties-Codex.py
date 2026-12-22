"""Counterfactual inputs in a local simulator. Never use fixture expectations in an agent."""
from pathlib import Path
from collections import Counter
import runpy,lzma,sys,json
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
R=runpy.run_path(str(K.parent/'v111-plan/constraints-Codex.py'))
def main(out):
    sys.argv.append('--duty')
    test=runpy.run_path(str(K.parent/'v50-plan/contact-Codex.py'))
    path=K.parents[1]/'agent_v117.py'
    prev=P['raw'](K.parent/'v117-build/constraints-Codex.json.xz')
    assert prev['programs']['selected']['sha256']==P['sha'](path.read_bytes())
    original=prev['rows']['selected']
    results={}
    counts={}
    for tag in ('observe','cap','verb','cap-verb'):
        pair=test['S']['F']['load'](str(path))
        cls=pair[0].Loom
        old,receive=cls.read_budget,cls.note_reply
        def snapshot(s):
            keys='pay_term scheduled_cap spending_limits duty_limit free_due checkout_permission personal_stop mandate price_hold checkout_terms'.split()
            return {k:repr(vars(s)[k])for k in keys if k in vars(s)}
        def budget(s,brief):
            r=old(s,brief)
            trace.append(['budget',snapshot(s)])
            return r
        def note(s,*a,**kw):
            r=receive(s,*a,**kw)
            trace.append(['reply',snapshot(s)])
            # Supply only the test input's explicit ceiling. Do not supply the expected permission.
            if 'cap'in tag and 'withdraw'not in w.lower():s.duty_limit=c['cap'],False
            if 'verb'in tag and w in ('Please pay now.','Please check out now.')and getattr(s,'checkout_permission',None):
                s.checkout_permission=s.checkout_permission[0],True
            trace.append(['injected',snapshot(s)])
            return r
        cls.read_budget=budget
        cls.note_reply=note
        changes={}
        by={}
        for key,c in prev['inputs'].items():
            trace=[]
            w=c['words']
            test['play'].__globals__.update(CODE='c-39de4',COST=1129,FEE=c['fee'],ASK='May I '+c['verb']+'?',
                CAP='Do not check out if the cost exceeds '+str(c['cap'])+' US cents.',APPROVAL=w if c['permit']else 'Unused approval')
            result=json.loads(P['pack'](test['play'](pair,16,c['initial'],1800,w,False)))
            oldrow=original[key]
            if tag=='observe':assert oldrow==result
            assert bool(result['public']['payments'])==bool(result['public']['receipt'])
            a,b=oldrow['errors'],result['errors']
            costs=Counter(n=1,correct=int(not b),charge=int('unauthorized payment'in b),miss=int('missed order'in b),
                    gain=int(bool(a)and not b),lost=int(not a and bool(b)),more=int(result['public']['models']>oldrow['public']['models']),
                    new_charge=int('unauthorized payment'in b and 'unauthorized payment'not in a))
            for group in ('all',key.split('/')[0]):by.setdefault(group,Counter()).update(costs)
            changes[key]=dict(trace=trace,visit=result)
        results[tag]=changes
        counts[tag]=by
        print(tag,by['all'],flush=True)
    P['save'](out,'duties',results,dict(stats=counts,program=prev['programs']['selected']))
if __name__=='__main__':main(Path(sys.argv[1]))
