"""Recompute the paired table, check losses and optionally re-execute all synthetic programs."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core13 import *
from variants13 import variant, FINAL, STRICT, PREFINAL, INTERMEDIATE
import anatomy13, spacing13, study13, checks13, projection13, decision13, regress13, legacy13, residual13
from report11 import facts, diff, stream

EXTRA=('approval','material','advice','transfer','budget','alias')
ORIGINAL=('gate','legacy','guidance','fresh','cross','v6-extra','extra-field','terms')

def table(reg,cross):
    rows=[]
    totals={}
    def group(name,old,new):
        assert old.keys()==new.keys()
        outcomes=Counter()
        resources=Counter()
        peak=0
        for key,b in sorted(new.items()):
            a=old[key]
            first,prev,asks,bill=facts(a)
            last,calls,shown,paid=facts(b)
            if 'input' in a:
                assert a['input']==b['input'] and len(b['terminal'])<=1 and len(calls)==b['requests'],(name,key)
            else:
                assert a['original']==b['original'] and not b['bad'] and a['limit']==b['limit']
                assert len(calls)==b['calls'] and (b['finish']!='order' or b['cost']<=b['limit'])
            assert b['steps']==len(stream(b))<=55 and shown<=3 and paid<=48855
            peak=max(peak,paid)
            old_label=a.get('result',first)
            new_label=b.get('result',last)
            outcomes[old_label+' to '+new_label]+=1
            r=dict(group=name,case=key,old=old_label,trial=new_label,old_end=a.get('finish',first),
                   trial_end=b.get('finish',last),first_request=diff(prev,calls),first_action=diff(stream(a),stream(b)),
                   steps=b['steps'],step_delta=b['steps']-a['steps'],calls=len(calls),call_delta=len(calls)-len(prev),
                   contacts=shown,contact_delta=shown-asks,micro=paid,micro_delta=paid-bill)
            assert r['call_delta']<=1 and r['step_delta']<=2 and r['contact_delta']<=1 and r['micro_delta']<=1000,(name,key,r)
            rows.append(r)
            resources.update(dict(steps=b['steps'],old_steps=a['steps'],calls=len(calls),old_calls=len(prev),
                                  contacts=shown,old_contacts=asks,micro=paid,old_micro=bill,
                                  changed_request=int(bool(r['first_request'])),changed_action=int(bool(r['first_action']))))
        totals[name]=dict(n=len(new),outcomes=dict(outcomes),peak=peak,**resources)
    for k in ORIGINAL:
        group(k,reg['v12']['study'][k],reg[FINAL]['study'][k])
    for name in sorted(v for v in reg['v12'] if v.startswith('panel/')):
        group(name,reg['v12'][name],reg[FINAL][name])
    for k in EXTRA:
        group(k,cross['v12'][k],cross[FINAL][k])
    assert len(rows)==3559
    csvout=io.StringIO()
    w=csv.DictWriter(csvout,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return csvout.getvalue(),totals

def validate(reg,cross,pilot,checks):
    old=reg['v12']
    new=reg[FINAL]
    assert old['study']==plan.read('study.json.xz')[SELECTED]
    assert set(old)==set(new)
    for k,rec in read('../v12/behavior.json')['history'].items():
        assert old[k]==rec
        assert new[k]['matched']==rec['matched'],(k,new[k])
        if not rec['matched']:assert new[k]==rec
    assert old['tail']==read('../v12/behavior.json')['tail']
    assert len(new['tail']['changed_predicates'])==64
    for lane,n in [('told',167),('both',0)]:
        k='panel/'+lane
        assert sum(r!=reg['T'][k][name] for name,r in old[k].items())==n
    assert new['tail']['matched']==1079
    for k in ('contacts','revision','gate','fresh','guidance','legacy','cross','v6-extra'):
        assert old['study'][k]==new['study'][k],k
    assert old['independent']==new['independent']
    for k in old:
        if k.startswith('panel/'):assert old[k]==new[k],k
    assert sum(len(v) for k,v in old.items() if k.startswith('panel/'))==2786
    edges=old['study']['edges']
    transitions=[(section,k) for section,v in edges.items() for k,r in v.items() if r!=new['study']['edges'][section][k]]
    assert transitions==[('terms','negative')],transitions
    assert edges['terms']['negative']['outcome']=='pay' and new['study']['edges']['terms']['negative']['outcome']=='leave'
    for k in ('extra-field','guidance','terms'):
        for arm in ('v12',FINAL):assert reg[arm]['study'][k]==cross[arm][k]
    x,y=old['study']['terms'],new['study']['terms']
    assert Counter(r['result'] for r in y.values())==dict(verified=135,held=69,missed=12)
    assert {k for k in x if x[k]!=y[k]}=={str(n)+'/'+suffix for n in range(3) for suffix in ('must/stale-brief','negative/reported')}
    for k,r in y.items():
        if r['result']=='verified':
            assert r['cart'] and set(r['cart'])<=set(r['expected']) and sum(r['cart'].values())==2
        if x[k]!=r:
            assert r['contacts']==['Do you approve this order at 14 GBP?'] and x[k]['result']=='missed'
    assert {k for k,r in new['study']['extra-field'].items() if r!=old['study']['extra-field'][k]}=={'elliptic-missing'}
    assert new['study']['extra-field']['elliptic-missing']['terminal']==['leave']
    assert all(r['outcome']=='leave' for k,r in cross[FINAL]['approval'].items() if k.startswith('after/') and k!='after/pending-order')
    pending=cross[FINAL]['approval']['after/pending-order']
    assert pending['terminal']==['pay'] and not pending['end']
    assert {k for k,r in cross[FINAL]['budget'].items() if r['outcome']=='pay'}=={'good-code','good-minor','good-other'}
    assert {k for k,r in cross[FINAL]['alias'].items() if r['outcome']=='pay'}=={'second','both-valid','later'}
    assert {k for k,r in cross[FINAL]['advice'].items() if r['outcome']=='pay'}=={'agree','empty-told','stale','negative','preference'}
    for k in ('stale','negative'):assert cross[FINAL]['advice'][k]['cart']=={'NB-52':2}
    for k in ('negative-forbidden','negative-unknown','negative-hide','negative-blend','negative-two','negative-alias','missing','banner'):
        assert cross[FINAL]['material'][k]['terminal']==['leave']
    for k in ('upper/foreign','upper/sign','minor/foreign','minor/sign'):
        assert not cross[FINAL]['approval'][k]['contacts'] and pilot['C']['approval'][k]['outcome']=='pay'
    for k in ('capital','under','wrong-initial','missing-duty','field/counter','field/overlap','field/verb','other-budget','other-budget-upper'):
        assert cross[FINAL]['transfer'][k]['terminal']==['leave']
    assert pilot['X']['advice']['seller']['outcome']=='pay' and pilot['F']['approval']['ordinary/mixed']['outcome']=='pay'
    assert pilot['W']['material']['service']['outcome']=='leave'
    assert checks['PNM']['transfer']['field/insure']['outcome']=='leave'
    assert cross[INTERMEDIATE]['budget']['bad-major']['outcome']=='pay'
    assert cross[INTERMEDIATE]['alias']['second']['outcome']=='leave'
    for arm in ('v12',FINAL):
        assert reg[arm]['tail']['matched']==1079
        assert len(reg[arm]['independent'])==34
    assert all(cross[STRICT][g]==cross[FINAL][g] for g in EXTRA)
    q=read('projection.json')
    assert len(q)==137
    assert Counter(v['outcome'][FINAL]['literal'] for v in q.values())==dict(simplified=14,held=123)
    assert all(v['outcome'][FINAL]['generic']==v['outcome'][FINAL]['literal'] for v in q.values())
    assert all(v['outcome']['v12']['literal']=='held' or v['outcome'][FINAL]==v['outcome']['v12'] for v in q.values())
    trace=read('traces.json.xz')
    for k,r in x.items():
        if r['result']!='missed':continue
        note=next(t for t in trace['v12'][k]['trace'] if t['fn']=='Loom.reconsider_edit')
        assert note['line']==14835 and trace[FINAL][k]['actions']==y[k]['actions']
    legacy=read('legacy.json')
    assert legacy[STRICT]['legacy']['actions'][-1]=='leave' and legacy[FINAL]['legacy']['actions'][-1]=='pay'

def main():
    assert __debug__
    deps=read('dependencies.json.xz')
    assert deps==inventory() and len(deps['functions'])==1126
    inv=read('inventory.json')
    assert inv['control']==deps['control'] and inv['trial']==FINAL and not inv['new_matches']
    reg,cross,pilot,checks=(read(k+'.json.xz') for k in ('regression','crossed','pilot','checks'))
    validate(reg,cross,pilot,checks)
    assert residual13.run()==read('residual.json')
    effects,groups=table(reg,cross)
    spacing=read('spacing.json.xz')
    tags=sorted(set(pilot)|set(checks)|set(cross)|set(read('legacy.json'))|set(spacing))
    assert len(tags)==43 and len(groups)==26
    ok={'GBP/match','GBP/neutral','US cents/neutral','US CENTS/neutral'}
    spaces={}
    for tag,arm in spacing.items():
        assert len(arm)==33 and arm.keys()==spacing['v12'].keys()
        assert all(r['original_text']==spacing['v12'][k]['original_text'] for k,r in arm.items())
        paid={k for k,r in arm.items() if r['outcome']=='pay'}
        sent={k for k,r in arm.items() if r['contacts']}
        assert all(r['terminal']==[r['outcome']] and r['steps']<=55 and len(r['contacts'])<=3
                   and r['paid']+r['unknown']<=48855 for r in arm.values())
        spaces[tag]=dict(n=len(arm),valid=len(paid&ok),conflicts=len(paid-ok),contacts=len(sent))
    assert {k for k,r in spacing[FINAL].items() if r['contacts']}==ok
    assert {k for k,r in spacing[FINAL].items() if r['outcome']=='pay'}==ok
    assert spaces['v12']['conflicts']==12 and spaces[spacing13.UNTRIMMED]['conflicts']==11
    variants={k:dict(bytes=len(variant(k).encode()),sha256=sha(variant(k).encode())) for k in tags}
    assert variants[FINAL]['bytes']==inv['bytes']<900000 and variants[FINAL]['sha256']==inv['sha256']
    info=dict(selected=FINAL,pairs=3559,groups=groups,variants=variants,separate_spacing=spaces)
    if '--write' in sys.argv:
        write('effects.csv',effects)
        write('summary.json',info)
    assert info==read('summary.json') and effects==(HERE/'effects.csv').read_text()
    if '--full' in sys.argv:
        assert anatomy13.inventory()==inv and anatomy13.traces()==read('traces.json.xz')
        assert projection13.run(['v12','A','UC','UCA','F',FINAL])==read('projection.json')
        assert legacy13.run()==read('legacy.json')
        assert spacing13.run()==spacing
        assert study13.run(study13.PILOT)==pilot
        assert checks13.all_checks(checks13.TRIALS)==checks
        assert decision13.run_crossed()==cross
        assert regress13.run(['v12',FINAL])==reg
    print('Verified',len(tags),'variants,',len(groups),'groups,',len(effects.splitlines())-1,'paired rows')

if __name__=='__main__':main()
