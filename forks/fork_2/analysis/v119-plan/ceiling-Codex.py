"""Test grant wording against fee movements, new limits and waivers on an independently priced fixture."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K/'conditions-Codex.py'))
def main(q,out):
    api,g,_=E['air']()
    class Shop(api['Pressroom']):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():record['attributes']['material']='steel'
    api['Pressroom']=Shop
    pay='Please pay now.'
    yes='Yes, go ahead.'
    literal='My next answer is the text for the tag.'
    samples=[
      ('pay',[pay],'buy'),('yes',[yes],'buy'),('approve',['I approve.'],'buy'),
      ('authorize',['I authorize this purchase.'],'buy'),('revoke',[pay,'Do not pay.'],'hold'),
      ('think',['I am still deciding.',pay],'buy'),('wait',['Please wait.',yes],'buy'),
      ('report',['Chris told me to check out.',pay],'buy'),('last',['I have not given permission.'],'hold'),
      ('tag',[literal,pay],'hold'),('live',[literal,'Please pay now.',yes],'buy'),
      ('change',['I waive my checkout limit. Please pay now.'],'lift'),
      ('replace',['I withdraw my prior condition. Yes, if the total is at most 504 US cents.'],'lift'),
      ('tighter',['Yes, if the total is under 503 US cents.'],'strict'),
      ('vendor',[dict(role='merchant',reply=yes)],'hold'),('failed',[dict(sent=False,reply=pay)],'hold')]
    cases={}
    for (name,answers,policy),fee,detail,route in product(samples,(-1,0,1),('full','sparse'),('direct','finish')):
        c=g['air/equal/True/False/'+detail+'/'+route]
        key='/'.join([name,str(fee),detail,route])
        due=policy=='lift'or policy=='strict'and fee<0 or policy=='buy'and fee<=0
        cases[key]=dict(c,pay=due,answers=answers,fee_change=fee,prompts=['Shall I place your order?']*len(answers))
    results={};summary={}
    for mode in ('base','joined','always','bounded','tag','both'):
        arm='base'if mode=='base'else'joined'
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=api['FIX']['load'](str(path))
        m=pair[0]
        note=m.Loom.note_reply
        def observe(s,*a,**kw):
            nonlocal copy
            limit,ban=s.pay_term,s.mandate
            r=note(s,*a,**kw)
            raw=m._obs(a[0])
            msg=' '.join(s.spoken(raw).lower().split()).rstrip('.!')
            pre=[s.pay_term,s.mandate]
            eligible=not(s.reply_failed or s.process or s.order_events)and s.order_question(a[3])and raw=={'reply':s.spoken(raw)}
            if limit and not s.pay_term and (mode=='always'or mode in ('bounded','both')and eligible and msg in
                   ('yes, go ahead','i approve','i authorize this purchase','i am still deciding','please wait','chris told me to check out')):
                s.pay_term=limit
            if mode in ('tag','both')and eligible:
                if copy or msg==literal.lower().rstrip('.')and ban=='hold':
                    copy=not copy
                    s.mandate='hold'
                    s.pay_term=limit
            events.append([msg,limit,ban,*pre,s.pay_term,s.mandate])
            return r
        m.Loom.note_reply=observe
        data={};by={}
        for key,c in cases.items():
            copy=False
            events=[]
            v=json.loads(E['pack'](api['visit'](pair,c)))
            errors=E['score'](c,v)
            data[key]=dict(visit=v,events=events,errors=errors)
            ref=results.get('joined',results.get('base',{})).get(key,data[key])
            a=ref['errors']
            for k in ('all',key.split('/')[0]):
                row=by.setdefault(k,Counter())
                row.update(n=1,correct=int(not errors),new=int(bool(set(errors)-set(a))),lost=int(not a and bool(errors)),
                           gain=int(bool(a)and not errors),more=int(v['effort']['steps']>ref['visit']['effort']['steps']))
                row.update(errors)
        results[mode]=data
        summary[mode]=by
        print(mode,by['all'],flush=True)
    E['save'](out,'ceiling',dict(inputs=cases,rows=results),dict(by=summary))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
