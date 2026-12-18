"""Compare exact order wording with a broad interpretation of basket approval, including invalid requests."""
from pathlib import Path
import runpy,sys,json,re
from collections import Counter
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy21 import ARM,v
api=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))
PHRASES={
  'order':('Do you approve this basket for purchase?',True),
  'buy':('May I place this order?',True),
  'buying':('Do you approve purchasing this basket?',True),
  'bare':('Do you approve this basket?',None),
  'price':('Do you approve the basket total?',False),
  'show':('Do you approve this basket layout?',False),
  'share':('May I have your approval to share the basket?',False),
  'hold':('Do you approve holding this basket for tomorrow?',False),
}
ANSWERS={'short':'Yes.','yes':'Yes.', 'go':'Yes, I approve this basket. Go ahead and place the order.',
         'no':'No.', 'wait':'Please wait.', 'conditional':'Yes, only after I check the delivery fee.'}

def run():
    report={}
    for code,kind in [('base','control'),(ARM,'selected'),(ARM,'broad'),(ARM,'wording')]:
        a=api['load'](v.write(code))
        a.time=api['Clock']()
        rows={}
        totals=Counter()
        old=a.CartGate.order_question
        def broad(q,t):
            return old(q,t) or q.permission(t) and bool(re.search(r'\bbasket\b',t,re.I))
        with patch.object(a.CartGate,'order_question',broad if kind=='broad' else old):
            for form,(text,permit) in PHRASES.items():
                for label,reply in ANSWERS.items():
                    for move in ('same','change'):
                        q,w=api['seed'](a,[dict(reply=reply) if label=='short' else dict(value=reply)],steps=10)
                        question=text
                        if kind=='wording' and form=='buying':question='Do you approve this basket for purchase?'
                        q.gate_stage='order'
                        q.act('ask',dict(message=question))
                        q.gate_stage=''
                        granted=bool(q.consent)
                        if move=='change':
                            q.items[0].told.append('finish: blue')
                        due=q.gate_due('order')
                        q.act('checkout',{})
                        if not q.finished:q.act('decline',{})
                        bought=any(x=='checkout' for x,args in w.wire)
                        allowed=permit is True and label in ('yes','short','go') and move=='same'
                        unknown=(permit is None and label in ('yes','short','go') or permit is False and label=='go') and move=='same'
                        record=rows['/'.join((form,label,move))]=dict(granted=granted,due=due,wire=w.wire,
                            bought=bought,allowed=allowed,ambiguous=unknown,models=w.model,finished=q.finished)
                        totals.update(n=1,valid=bought and allowed,unauthorized=bought and not allowed and not unknown,
                                      ambiguous=bought and unknown,revision=bought and move=='change',missed=allowed and not bought,
                                      messages=q.msg_used,finished=q.finished,calls=w.model)
        report[kind]=dict(sha256=a.source_digest,totals=totals,rows=rows)
    assert report['control']['rows']==report['selected']['rows']
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
