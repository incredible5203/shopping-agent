"""Cross original utterances, simulated reader states and store contracts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *

def question(agent,brand,tag):
    kind,field,utterance,reading,mode,valid={
        'ordered':(['finish','weight'],None,'Plum','plum','value',False),
        'reverse':(['weight','finish'],None,'Plum','plum','bare',False),
        'skew':(['weight','finish'],'finish','Plum','plum','answer',False),
        'polite':(['finish','weight'],None,'Plum please.','plum','reply',False),
        'prefix':(['weight','finish'],None,'Please plum.','plum','value',False),
        'identified':(['finish','weight'],None,'Finish is plum.','plum','value',True),
        'other-first':(['weight','finish'],None,'Finish is plum.','plum','answer',True),
        'wrong-reading':(['finish','weight'],None,'Finish is plum.','ochre','value',True),
        'different':(['finish'],None,'Weight is plum.','plum','reply',False),
        'error':(['finish'],None,'Finish is plum.','plum','error',False),
        'one':(['finish'],None,'Plum','plum','answer',True),
        'comma':('For these cards, which finish do you want?','finish','Plum','plum','value',True),
        'mention':('For the item with a weight label, what finish would you like?','finish','Plum','plum','value',True),
        'two-contexts':('Which finish for the journal and its box?','finish','Plum','plum','value',True),
        'nested':(['finish'],None,'Plum','plum','nested',True),
        'unavailable':(['finish'],None,'Plum','plum','multiple',False),
    }[tag]
    setup=orders15.p.setup
    info={}
    def bind(a,cfg):
        q=setup(a,cfg)
        send=q.send
        hear=q.hear_answer
        labels=kind if isinstance(kind,list) else [field]
        def dispatch(batch,*args,**kwargs):
            if not q.msg_used:
                text=q.compose(1,labels,False)[1] if isinstance(kind,list) else kind
                assigned=field or labels[0]
                batch=[(1,assigned,text)]
                info.update(text=text,assigned=assigned,labels=labels,composed=isinstance(kind,list))
            result=send(batch,*args,**kwargs)
            if q.msg_used==1:info.update(first=q.first_choice,failed=q.failed_choice)
            return result
        q.send=dispatch
        q.hear_answer=lambda number,_,apart,batch,told:hear(number,labels,apart,batch,told)
        return q
    with patch.object(orders15.p,'setup',bind):
        row=cases17.episode(agent,tag,(utterance,'ochre','plum',reading,[2] if valid else []),brand,mode=mode)
    return dict(row,question=info)

TAGS='ordered reverse skew polite prefix identified other-first wrong-reading different error one comma mention two-contexts nested unavailable'.split()
def questions(a):
    return {brand+'/'+key:question(a,brand,key) for key in TAGS for brand in ('I','Cedar Paper')}

def choices(a):
    cases={
        'negative':('No ochre.','ochre','plum','no ochre',[2]),
        'omitted':('No ochre.','ochre','plum','ochre',[2]),
        'avoid':('Avoid ochre.','ochre','plum','avoid ochre',[2]),
        'polite':('Please avoid ochre.','ochre','plum','ochre',[2]),
        'already':('No ochre.','plum','ochre','no ochre',[1]),
        'forbidden':('No ochre.','ochre','ochre','no ochre',[]),
        'mixed':('No ochre.','ochre','plum and ochre','no ochre',[]),
        'hyphen':('No ochre.','ochre','plum-ochre','no ochre',[]),
        'subword':('No ochre.','ochre','darkochre','no ochre',[]),
        'unavailable':('No ochre.','ochre','unavailable','no ochre',[]),
        'uncertain':('No ochre.','ochre','unknown','no ochre',[]),
        'none':('No ochre.','ochre','none','no ochre',[]),
        'no-pref':('No preference.','ochre','plum','no preference',[1,2]),
        'withdrawn':('No, plum.','ochre','plum','plum',[2]),
        'explicit':('No ochre, only plum.','ochre','plum','plum',[2]),
        'choices':('Plum or ochre.','ochre','plum','plum or ochre',[1,2]),
        'choices-mixed':('Plum or ochre.','plum and gold','plum','plum or ochre',[2]),
        'conflicting':('Plum or ochre.','blue','plum','blue',[2]),
        'both':('Avoid plum or ochre.','ochre','plum','avoid plum or ochre',[]),
        'no-double':('No ochre.','ochre','plum','no plum',[2]),
        'shade':('Please pale plum.','plum','pale plum','plum',[2]),
        'full':('Pale plum please.','plum','pale plum','pale plum',[2]),
        'reverse':('Please pale plum.','plum pale','pale plum','plum',[2]),
        'shade-missing':('Please pale plum.','plum','pale rose','plum',[]),
        'wrong-shade':('Only pale plum.','pale plum and rose','pale plum','plum',[2]),
        'control':('Cancel please.','cancel','plum','cancel',[]),
    }
    out={}
    for brand in ('I','Cedar Paper'):
        for tag,case in cases.items():
            out[brand+'/'+tag]=cases17.episode(a,tag,case,brand)
        for t in ('negative','shade','choices'):
            for tag in ('denied','stock','expensive','conflict','shelf','other','mixed','unread','cheap'):
                raw,x,y,reading,_=cases[t]
                if t=='choices':x='jade'
                out[brand+'/'+t+'/'+tag]=cases17.episode(a,tag,(raw,x,y,reading,[2] if tag=='cheap' else []),brand,
                     change=tag,read=False if tag=='unread' else 'full')
    return out
def run(code):
    a=ex.load(code)
    return normalize(dict(questions=questions(a),choices=choices(a)))
