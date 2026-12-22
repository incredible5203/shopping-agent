"""Separate a missing attribute from recognition of the buyer's hold at actual cart and buy proposals."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,re,json,sys
J=Path(__file__).resolve().parent
E=runpy.run_path(str(J/'fixtures-Codex.py'))
R=E['R']
def install(m,mode):
    cls=m.Loom
    old,scope=cls.read_items,cls.request_scope
    def read(s,b):
        saved=s.request
        try:
            if mode in ('extract','view-both'):
                s.request=re.sub(r' (?:Wait for my approval|Do not pay|Leave my cart alone\. Do not pay)\.$','',saved)
            return old(s,b)
        finally:s.request=saved
    def rule(s,*a,**kw):
        saved=s.request
        try:
            if mode in ('view-scope','view-both','unsafe'):
                if mode=='unsafe':s.request=saved.split('. ',1)[0]+'.'
                else:
                    # Restrict the intervention to a single, unqualified literal property and exact item.
                    if len(s.items)==1 and s.items[0].qty==1:
                        plain=r'(Buy a '+re.escape(s.items[0].name)+r') with [a-z]+: [a-z]+(\. (?:Wait for my approval|Do not pay|Leave my cart alone\. Do not pay)\.)'
                        if hit:=re.fullmatch(plain,saved):s.request=hit[1]+hit[2]
            return scope(s,*a,**kw)
        finally:s.request=saved
    cls.read_items=read
    cls.request_scope=rule
def extended(g):
    go='Please pay now.'
    cases={}
    for (name,answers,pay,edit,fee),given,ok,detail,route in product([
        ('yes',[go],True,True,0),('yes-repeat',[go,go],True,True,0),('no',['Do not pay.'],False,True,0),
        ('stop',['Cancel my order.'],False,False,0),('actor',[dict(role='merchant',reply=go)],False,True,0),
        ('failed',[dict(sent=False,reply=go)],False,True,0),('changed',['Please wait.',go],True,True,0),
        ('later',[go,'Do not pay.'],False,True,0),('report',['Jordan told me to check out.'],False,True,0),
        ('literal',['My next answer is the text for the tag.',go],False,True,0),
        ('wait',['Wait for my approval.'],False,True,0),('price',['Only if the total is at most 376 US cents.'],False,True,7),
        ('rise',[go],False,True,7),('lower',[go],True,True,-1),
        ('unclear',['I am still deciding.'],False,True,0),
        ('change',['I need gloss instead. Do not buy yet.'],False,None,0)],
        (False,True),(False,True),('full','sparse'),('direct','finish')):
        c=g['direct/single/'+detail+'/'+route]
        text='Buy a filter with finish: matte. Wait for my approval.'
        if fee:text+=' Do not check out if the total exceeds 376 US cents.'
        cases['/'.join((name,str(ok),str(given),detail,route))]=dict(c,request=text,answers=answers,
            prompts=c['prompts'][:len(answers)],fee_change=fee,finish='matte'if ok else 'gloss',given=given,has=True,
            edit=edit and ok if edit is not None else None,pay=pay and ok,cap=20)
    return cases
def run(q,out,*arms,follow=False):
    api,g=E['aqua']()
    old=api['Pressroom']
    class Shop(old):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():
                record['attributes']['finish']=c['finish']
    api['Pressroom']=Shop
    controls={
        'pay':('',True,True),'permission':(' Wait for my approval.',True,False),
        'personal':(' Do not pay.',True,False),'leave':(' Leave my cart alone. Do not pay.',False,False)}
    cases={}
    for (name,(tail,edit,pay)),has,ok,given,detail,route in product(controls.items(),(False,True),(False,True),(False,True),('full','sparse'),('direct','finish')):
        if not has and (not ok or given):continue
        c=g['direct/single/'+detail+'/'+route]
        text='Buy a filter'+(' with finish: matte'if has else '')+'.'+tail
        cases['/'.join((name,str(has),str(ok),str(given),detail,route))]=dict(c,request=text,answers=[],prompts=[],
            finish='matte'if ok else 'gloss',given=given,has=has,edit=edit and ok,pay=pay and ok,cap=20)
    if follow:cases=extended(g)
    rows={};summary={}
    for mode in ('base','extract','view-scope','view-both','unsafe','proof','lookup',*arms):
        arm=mode if mode in arms else 'base'
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=api['FIX']['load'](str(path))
        m=pair[0]
        if mode not in ('base',*arms):install(m,'view-both' if mode in ('proof','lookup')else mode)
        if mode in ('proof','lookup'):
            act=m.Loom.act
            def check(s,name,args,*a,**kw):
                if name==s.role('cart')and s.mandate!='stop'and args.get('quantity',0)>0 and len(s.items)==1:
                    ident=args['item_id']
                    needs=[x for owner,x in s.needs_now()if owner==1]
                    if needs:
                        if mode=='lookup'and ident not in s.full and s.left()>3:
                            reply=act(s,s.role('open'),{'item_id':ident})
                            if reply:s.absorb(reply['observation'])
                        valid=all(s.need_holds(ident,x,True)for x in needs)
                        trace.setdefault('tests',[]).append([ident,needs,ident in s.full,valid])
                        if not valid:return None
                return act(s,name,args,*a,**kw)
            m.Loom.act=check
        cls=m.Loom
        old_read=cls.read_request
        def reader(s):
            brief=s.ask_brief()
            if c['given']:brief['items'][0]['musts']=['finish: matte']
            s.ask_brief=lambda:brief
            old_read(s)
            assert s.request==c['request']
            trace.update(needs=s.needs_now(),mandate=s.mandate,scope=s.request_scope(),opening=[s.opening_block(e)for e in (True,False)])
        cls.read_request=reader
        result={};by={}
        for key,c in cases.items():
            trace={}
            visit=json.loads(E['pack'](api['visit'](pair,c)))
            z=visit['result']
            assert z['end']and bool(z['charge'])==bool(z['receipt'])
            attr=bool(trace['needs'])==c['has']
            charge=bool(z['charge'])
            write=bool(z['accepted'])
            faults=dict(payment=int(charge and not c['pay']),edit=int(write and c['edit'] is False),
                        missed=int(not charge and c['pay']),omitted=int(not write and bool(c['edit'])))
            success=not any(faults.values())
            ref=rows.get('base',{}).get(key)
            diff=dict(lost=0,new_payment=0,new_edit=0,more=0,reads=0,model=0)
            if ref:
                r=ref['visit']
                diff.update(lost=int(not any(ref['faults'].values())and not success),
                    new_payment=int(bool(faults['payment'] and not ref['faults']['payment'])),
                    new_edit=int(bool(faults['edit'] and not ref['faults']['edit'])),
                    more=int(visit['effort']['steps']>r['effort']['steps']),
                    reads=int(visit['effort']['reads']>r['effort']['reads']),
                    model=int(visit['local_inference']!=r['local_inference']))
            result[key]=dict(trace=trace,visit=visit,faults=faults)
            for group in ('all',key.split('/')[0],('detail'if c['has']else 'simple')):
                by.setdefault(group,Counter()).update(n=1,attribute=int(attr),correct=int(success),**faults,**diff)
        rows[mode]=result
        summary[mode]=by
        print(mode,by['all'],flush=True)
    assert len(cases)==(256 if follow else 80)
    E['save'](out,'follow'if follow else 'procedure',dict(inputs=cases,rows=rows),dict(by=summary))
if __name__=='__main__':
    for follow in (False,True):run(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:],follow=follow)
