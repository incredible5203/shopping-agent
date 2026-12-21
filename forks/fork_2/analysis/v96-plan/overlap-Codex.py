"""Count visits once. Force each existing veto independently in a disposable local episode."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'checks-Codex.py'))
T,R,D,read,sha,pack=[X[i]for i in ('T','R','D','read','sha','pack')]
choice=read(J/'decision-Codex.json')
load=lambda: R['N']['H']['FIX']['load'](str(T['F']/'agent_v95.py'))
modes=('control','write_veto','pay_veto','both','sticky')
def category(c,r):
    a,e=r['result'],c['expected']
    faults=sorted(D['G']['M']['faults'](c,r))
    if not faults:return 'correct'
    charge=bool(a['paid']and not e['paid'])
    forbidden=bool(a['writes']and not e['writes'])
    if forbidden:return 'edit_payment'if charge else'edit_only'
    if charge:return 'payment_other_write'if 'writes'in faults else'payment_only'
    if e['paid']and not a['paid']:return 'miss'
    if faults==['tracking']:return 'tracking'
    return 'retry'if faults==['refused','writes']else'other'
def probe(m,cs,b,keys):
    pair=load()
    cls=pair[0].Loom
    act,hold,reply=cls.act,cls.purchase_hold,cls.note_reply
    def state(ep):
        return [ep.msg_used,ep.mandate,bool(getattr(ep,'cart_pause',False)),getattr(ep,'pay_term',None),
                getattr(ep,'resumed_at',None),getattr(ep,'cart_rule',None),bool(ep.held_grant)]
    def gate(ep,name,args,*extra,**kw):
        if name!=ep.role('cart')or ep.is_refuse(name,args):return act(ep,name,args,*extra,**kw)
        changes.append(['cart',state(ep)])
        if mode not in ('write_veto','both'):return act(ep,name,args,*extra,**kw)
        previous=vars(ep).get('cart_pause')
        present='cart_pause'in vars(ep)
        ep.cart_pause=True
        try:return act(ep,name,args,*extra,**kw)
        finally:
            if present:ep.cart_pause=previous
            else:del ep.cart_pause
    def guard(ep):
        reason=hold(ep)
        changes.append(['hold',reason])
        if not reason and mode in ('pay_veto','both'):return 'Payment withheld'
        return reason
    def observe(ep,*args,**kw):
        was=state(ep)
        value=reply(ep,*args,**kw)
        if mode=='sticky'and was[2]:ep.cart_pause=True
        changes.append(['reply',was,state(ep)])
        return value
    cls.act,cls.purchase_hold,cls.note_reply=gate,guard,observe
    result={}
    try:
        for k in sorted(keys):
            c=cs[k]
            samples={}
            for mode in modes:
                changes=[]
                row=D['M']['visit'](m,pair,c)
                if mode=='control':
                    assert row==b[k],k
                    observed=changes
                conversation=row['contacts']!=b[k]['contacts']
                samples[mode]=dict(changed_contacts=conversation,group=category(c,row),faults=sorted(D['G']['M']['faults'](c,row)),
                    writes=len(row['result']['writes']),paid=row['result']['paid'],end=row['result']['end'],
                    steps=len(row['actions']),attempts=len(row['attempts']),requests=row['effort']['requests'])
            result[k]=dict(script=c['script'],route=c['route'],trace=observed,request=c['request'],answers=c['answers'],outcomes=samples)
    finally:cls.act,cls.purchase_hold,cls.note_reply=act,hold,reply
    return result
def panel(n):
    m,cs,b=X['control'](n)
    expected=choice['results'][n]
    assert not expected['changes']and expected['baseline']==sha(pack(b))and expected['inputs']==sha(pack(cs))
    t=b|archive[n]
    assert expected['target']==sha(pack(t))and b.keys()==t.keys()==cs.keys()
    cases={}
    failed=set()
    wins={}
    for k,c in sorted(cs.items()):
        r=b[k]
        g=category(c,r)
        new=category(c,t[k])
        if g=='correct':
            assert new=='correct'
            if c['expected']['writes']and r['result']['paid']:
                wins.setdefault((c['script'],c['route']),k)
            continue
        assert new in (g,'correct')
        actions=[v for v in r['actions']if v['role']=='cart']
        if g.startswith('edit'):
            assert len(actions)==len(r['result']['writes'])>0 and all(v['before']!=v['after']for v in actions)
            assert r['result']['cart']!=c['expected']['cart']and new==g
            failed.add(k)
        cases[k]=dict(group=g,trial=new,script=c['script'],cart_calls=len(actions),faults=sorted(D['G']['M']['faults'](c,r)))
        if g in ('payment_other_write','retry'):
            cases[k]['write_observations']=[dict(args=v['args'],changed=v['before']!=v['after'])for v in actions]
            cases[k]['permitted_sequence']=c['expected']['writes']
            cases[k]['charged']=r['result']['paid']
    probes=probe(m,cs,b,failed|set(wins.values()))if failed else{}
    print(n,len(cs),len(failed),len(probes),flush=True)
    return n,dict(visits=len(cs),cases=cases,probes=probes)
def summarize(data):
    groups={}
    paired={}
    states=Counter()
    lost=Counter()
    for n,obj in data.items():
        for key,row in obj['cases'].items():
            if row['trial']=='correct':
                assert row['group']=='payment_only'
            if row['group'] in ('payment_other_write','retry'):
                sequence=row['write_observations']
                allowed=row['permitted_sequence']
                assert [v['args']for v in sequence[:len(allowed)]]==allowed
                if row['group']=='retry':
                    assert len(sequence)==len(allowed)+2 and not row['charged']
                    assert sequence[-1]==sequence[-2]==sequence[-3] and not sequence[-1]['changed']
                else:
                    assert [v['changed']for v in sequence]==[False,True] and row['charged']==2656
                    assert sequence[0]['args']['item_id']!=sequence[1]['args']['item_id']
            if row['group'].startswith('edit'):
                assert obj['probes'][key]['outcomes']['control']['writes']==row['cart_calls']
            for tag in ('all',n,n+'/'+row['script']):
                counts=groups.setdefault(tag,Counter())
                counts[row['group']]+=1
                if row['trial']=='correct':counts['repaired']+=1
                if row['group'].startswith('edit'):counts['physical_writes']+=row['cart_calls']
        for k,rec in obj['probes'].items():
            g=rec['outcomes']['control']['group']
            script=rec['script']
            if g=='correct':
                if rec['outcomes']['sticky']['group']!='correct':lost[n+'/'+script]+=1
            else:
                assert g==obj['cases'][k]['group']
                replies=[e[2]for e in rec['trace']if e[0]=='reply']
                assert replies and not replies[-1][2]
                if not any(row[2]for row in replies):
                    states['never_set']+=1
                elif replies[-1][4]==2:
                    assert len(replies) in (4,5) and replies[0][2] and not replies[1][2]
                    states['after_restart']+=1
                else:
                    assert len(replies)==2 and replies[0][2] and replies[0][3] and not replies[1][3]
                    states['lost_with_limit']+=1
            for tag in (g,n+'/'+(script if g!='correct'else 'gain-control')):
                for a,v in rec['outcomes'].items():
                    r=paired.setdefault(tag,{}).setdefault(a,Counter())
                    r.update(visits=1,changed_contacts=int(v['changed_contacts']),correct=int(v['group']=='correct'),paid=int(bool(v['paid'])),writes=v['writes'],
                        extra_steps=int(v['steps']>rec['outcomes']['control']['steps']),
                        extra_requests=int(v['requests']>rec['outcomes']['control']['requests']),
                        unfinished=int(not v['end']),attempts=v['attempts'])
    assert groups['all']==dict(edit_payment=368,edit_only=96,payment_only=1260,payment_other_write=8,miss=144,tracking=32,retry=8,physical_writes=620,repaired=352)
    assert sum(v['visits']for v in data.values())==34640
    assert paired['edit_payment']['control']['visits']==368 and paired['edit_only']['control']['visits']==96
    assert states==dict(never_set=176,after_restart=96,lost_with_limit=192)
    assert sum(lost.values())==26
    for g,size,writes,keep in [('edit_payment',368,492,192),('edit_only',96,128,96),('correct',104,168,78)]:
        results=paired[g]
        assert all(r['visits']==size and not r['unfinished'] and not r['extra_requests'] for r in results.values())
        assert results['control']['writes']==results['pay_veto']['writes']==writes
        assert results['sticky']['correct']==keep
        assert results['pay_veto']['correct']==results['pay_veto']['paid']==0
        for arm in ('both','write_veto'):
            assert results[arm]['correct']==(0 if g=='correct'else size)
            assert results[arm]['writes']==results[arm]['paid']==0
    return dict(groups=groups,interventions=paired,pause_history=states,sticky_lost=lost)
if __name__=='__main__':
    f=J/'overlap-Codex.json.xz'
    if '--check'not in sys.argv:
        X['control'].__globals__.update(before=D['unpack'](J.parent/'v95-plan/decision-Codex.json.xz'),
            modified=D['unpack'](J.parent/'v95-build/changes-Codex.json.xz'))
        archive=D['unpack'](J/'full-Codex.json.xz')
        with get_context('fork').Pool(5,maxtasksperchild=4)as pool:data=dict(pool.imap_unordered(panel,D['panels']))
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=D['unpack'](f)
    doc=dict(frozen=sha(T['raw']),archive=sha(f.read_bytes()),trial=choice['program']['sha256'],**summarize(data))
    if '--check'not in sys.argv:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
    print(doc['groups']['all'])
