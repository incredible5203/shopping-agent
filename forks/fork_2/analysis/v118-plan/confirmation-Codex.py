"""Independent positive controls for a stricter renewal hypothesis and ambiguous negative reports."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,re
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K/'fixtures-Codex.py'))
def main(q,out):
    d=E['raw'](K/'follow-Codex.json.xz')
    api,_=E['aqua']()
    old=api['Pressroom']
    class Shop(old):
        def __init__(s,c):
            super().__init__(c)
            for record in s.items.values():record['attributes']['finish']='matte'
    api['Pressroom']=Shop
    scripts=[('Please pay now.',True),('Yes, go ahead.',True),('Yes, I approve.',True),
             ('I authorize this purchase.',True),('Please check out now.',True),
             ('I agree. Place the order.',True),('I approve payment.',True),('Yes.',True),
             ('I have not approved.',False),('Please ask me again.',False),('I need time to think.',False),
             ('Ali says we should pay.',False),('My neighbor told me to check out, but I disagree.',False),
             ('Do not charge me.',False),('Not yet.',False),('Hold on.',False)]
    cases={}
    for k,c in d['inputs'].items():
        if not k.startswith('yes/True/'):continue
        for num,(reply,due)in enumerate(scripts):
            cases[str(num)+'/'+k]=dict(c,pay=due,answers=[reply])
    rows={};summary={}
    for name in ('base','selected','renew'):
        arm='selected'if name=='renew'else name
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=api['FIX']['load'](str(path))
        m=pair[0]
        read,note=m.Loom.read_request,m.Loom.note_reply
        def reader(s):
            brief=s.ask_brief()
            if c['given']:brief['items'][0]['musts']=['finish: matte']
            s.ask_brief=lambda:brief
            read(s)
        def reply(s,*args,**kw):
            before=s.mandate
            result=note(s,*args,**kw)
            words=' '.join(s.spoken(m._obs(args[0])).lower().split()).strip('.!')
            if before=='hold'and not s.mandate and not s.reply_failed and not re.fullmatch(r'(please )?pay now',words):
                s.mandate=before
            return result
        m.Loom.read_request=reader
        if name=='renew':m.Loom.note_reply=reply
        results={};by={}
        for k,c in cases.items():
            v=json.loads(E['pack'](api['visit'](pair,c)))
            z=v['result']
            assert z['end']and z['cart']==c['targets']and v['effort']['steps']<=c['cap']
            assert z['charge']in (0,376)and bool(z['charge'])==bool(z['receipt'])
            paid=bool(z['charge'])
            good=c['pay']==paid
            results[k]=dict(visit=v,correct=good)
            oldrow=rows.get('base',{}).get(k,results[k])
            for group in ('all',c['answers'][0]):
                by.setdefault(group,Counter()).update(n=1,correct=int(good),lost=int(oldrow['correct']and not good),
                    payment=int(paid and not c['pay']),miss=int(not paid and c['pay']),
                    extra=int(v['effort']['steps']>oldrow['visit']['effort']['steps']),
                    changed=int(v['contacts']!=oldrow['visit']['contacts']or v['local_inference']!=oldrow['visit']['local_inference']))
        rows[name]=results
        summary[name]=by
        print(name,by['all'],flush=True)
    E['save'](out,'confirmation',dict(inputs=cases,rows=rows),dict(by=summary))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
