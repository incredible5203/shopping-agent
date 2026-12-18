"""Separate dialogue, owner and key effects. Recorded message text is public evidence only."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paid21 import panel,replay,s
from anatomy21 import ARM,v
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))

def contacts(a):
    rows={}
    counts={}
    q=object.__new__(a.Heron)
    for c,r,actions,_ in panel():
        asked=said=0
        repeated=0
        approval=None
        for i,t,o,shop in replay(c,actions):
            if t['name']!='contact_customer':continue
            words=t['args']['note_text']
            if shop.asked:
                line=c['lines'][c['hidden']]
                if not asked:asked=i
                elif s.tokens(line['criterion']['field'])<=s.tokens(words):repeated+=1
            if o.get('value','').startswith('Yes, I approve'):
                said=i
                approval=q.order_question(words)
        if r['verdict']=='false_decline':
            group=('empty' if not shop.cart else 'fit' if s.evaluate(c,'order',shop.cart,True,True,False)=='correct_order' else 'mismatch')
        else:group=r['verdict']
        need=len(c['lines']) if not shop.cart else 0
        need+=int(c['approval'] and not shop.consent)+1
        left=56-len(actions)
        g=counts.setdefault(group,Counter())
        g.update(n=1,field_obtained=bool(asked),repeated_field=bool(repeated),approval_required=c['approval'],
                 consent=shop.consent and c['approval'],different_intent=approval is False and shop.consent and c['approval'],
                 contact_short=c['approval'] and not shop.consent and shop.messages==3,
                 action_short=need>left,remaining_contact=shop.messages<3)
        rows[c['task']]=[asked,repeated,said,approval,left,3-shop.messages,group]
    return dict(counts=counts,tasks=rows)

def isolated(a):
    rows={}
    for pair in (False,True):
        for named in (False,True):
            for stage in ('','choose'):
                for source in ('exact','other','unread','unaccepted'):
                    for limit in (2,3):
                        text='Ask which finish I require for the '+('mug' if named else 'item')+'.'
                        ask=dict(step=text,when='choose',reply=True,messages=1)
                        consent=dict(step=api['check'].DUTY,when='order',messages=1,reply=True)
                        reply='For mugs, I require finish exactly "matte".' if source!='other' else 'For plates, I require finish exactly "matte".'
                        q,w=api['seed'](a,[dict(value=reply),'I have no other preferences.'],steps=10,
                                         messages=limit,duties=[ask,consent])
                        if pair:q.items.append(a.Item('plate','plates',1,[]))
                        q.brief['ask_first']=['finish']
                        q.request='Order one from category "mugs". Ask me which "finish" I need.'
                        q.cart_lines={}
                        q.gate_stage=stage
                        batch=q.send([(1,'finish','Which finish do you require for the mug?')],1)
                        assert len(batch)==1
                        if source=='unaccepted':q.items[0].told.append('finish: matte')
                        heard={'needs':[dict(item=1 if source=='exact' else 2,need='finish: matte')]} if source in ('exact','other') else {}
                        with patch.object(q,'hear',return_value=heard):
                            q.finish_ask(1,['finish'],['finish'],batch,[])
                        q.gate_stage=''
                        raw=q.choice_ready() and not q.gate_due('choose')
                        q.verify_lines('choose',dict(steps=[dict(done=True,step=text,lines=[1])]))
                        verified=q.choice_ready() and not q.gate_due('choose')
                        available=q.msgs_free()
                        again=q.send([(1,'finish','Which finish do you require for the mug?')],1)
                        key='/'.join(map(str,(pair,named,stage or 'interview',source,limit)))
                        rows[key]=dict(owner=q.choice_fields(ask),raw=raw,verified=verified,available=available,
                                       reserved=q.reserved(),second=bool(again),wire=w.wire,
                                       ready=q.choice_ready(),pending=q.gate_due('choose'),tried=bool(q.field_tries),
                                       confirmed=bool(q.field_done),consent=bool(q.consent))
    return rows

def run():
    report={}
    for code in ('base',ARM):
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        trials=isolated(a)
        bound=contacts(a)
        if code=='base':baseline=trials, bound
        assert baseline==(trials,bound)
        report[code]=a.source_digest
    return dict(arms=report,recorded=bound,controlled=trials)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
