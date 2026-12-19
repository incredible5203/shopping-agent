"""Cross the question and its observed label with the same customer and reader."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core18 import *

def ask(a,brand,label,question,raw='Mauve',parsed='mauve',target=True,mode='value',control=''):
    real=orders15.p.setup
    bind={}
    def setup(agent,cfg):
        q=real(agent,cfg)
        send=q.send
        def replacement(batch,*args,**kwargs):
            if not q.msg_used:
                text=question
                if isinstance(question,list):
                    fields,text=q.compose(1,question,False)
                    assert text and fields==question
                    bind['composed']=fields
                batch=[(1,label,text)]
                bind['question']=text
            sent=send(batch,*args,**kwargs)
            if q.msg_used==1:
                bind.update(choice=q.first_choice,failed=q.failed_choice)
            return sent
        q.send=replacement
        return q
    with patch.object(orders15.p,'setup',setup):
        r=cases17.episode(a,control,(raw,'jade','mauve',parsed,[2] if target else []),brand,
                          mode=mode,read=False if control=='missing-read' else 'full',change=control)
    return dict(r,bind=bind)

def questions(a):
    rows={}
    for brand in ('Z','Paper Works'):
        for name,text,target in (
              ('exact','Which finish would you like?',True),
              ('comma','For this card, which finish would you like?',True),
              ('and','Which finish for this card and its matching sleeve?',True),
              ('ordinary',['finish'],True),('two',['finish','weight'],False),
              ('different','Which weight would you like?',False),
              ('missing','Which brand would you like?',False),
              ('either','Which finish or weight would you like?',False),
              ('two-and','Which finish and weight would you like?',False),
              ('unrelated-and','For gifts and letters, which finish would you like?',True),
              ('extra','Which finish would you like for the card with a weight label?',True)):
            rows[brand+'/'+name]=ask(a,brand,'finish',text,target=target)
        for tag,raw,mode,flag in (
              ('nested','Mauve','nested',True),('error','Mauve','error',False),
              ('single','Mauve','answer',True),('multi','Mauve','multiple',False),
              ('polite','Mauve please.','value',True),('prefixed','Please mauve.','value',True),
              ('emphasis','Only mauve.','value',True),('exactly','Exactly mauve.','value',True),
              ('compound-labelled','Finish is mauve.','value',True)):
            text=['finish','weight'] if tag=='compound-labelled' else ['finish']
            rows[brand+'/'+tag]=ask(a,brand,'finish',text,raw=raw,mode=mode,target=flag)
        for tag in ('stock','expensive','conflict','shelf','denied','missing-read'):
            rows[brand+'/guard-'+tag]=ask(a,brand,'finish','For this card, which finish would you like?',
                                             target=False,control=tag)
    return rows

NUM={
    'integer':('Series 23.','series','series 23','series',[2]),
    'decimal':('Series 2.3.','series','series 2.3','series',[2]),
    'reversed':('2.3 mm.','mm','2.3 mm','mm',[2]),
    'suffix':('Mode 2.3.','mode','mode 2.3','mode',[2]),
    'full':('Series 2.3.','series','series 2.3','series 2.3',[2]),
    'precise':('Series 2.3.','series 2.30','series 2.3','series',[2]),
    'short':('Series 2.3.','series 2','series 2.3','series',[2]),
    'long':('Series 2.3.','series 2.3 / blue','series 2.3','series',[2]),
    'missing':('Series 2.3.','series','series 2.4','series',[]),
    'mixed':('Series 23.','Series 23 / 25','Series 23','Series 23',[2]),
    'negative':('Avoid series 23.','series 23','series 23','avoid series 23',[]),
    'alternative':('Series 23 or 24.','series 23','series 24','series 23 or 24',[1,2]),
    'ordinal':('Edition 08.','edition 8','edition 08','edition',[2]),
    'alone':('Edition 60.','edition 60','edition','edition',[1]),
    'full-shift':('Edition 60.','60 edition','edition 60','edition 60',[2]),
    'reverse-full':('32 cm.','cm 32','32 cm','32 cm',[2]),
    'unit':('40 mm.','mm','40 mm','mm',[2]),
    'model':('Edition 207.','edition','edition 207','edition',[2]),
    'absent':('Edition 207.','edition','other','edition',[]),
    'full-disjoint':('Edition 207.','edition 208','edition 207','edition 207',[2]),
    'typo':('Series 2.3.','series 2.4','series 2.3','series 2.4',[2]),
    'number-only':('Series 2.3.','2.3','series 2.3','2.3',[2])}

def numbers(a):
    rows={}
    for brand in ('P','Spring Editions'):
        for name,case in NUM.items():
            rows[brand+'/'+name]=cases17.episode(a,name,case,brand)
        for change in ('cheap','stock','expensive','conflict','shelf','denied','missing-read','other','mixed'):
            case=(*NUM['decimal'][:4],[2] if change=='cheap' else [])
            rows[brand+'/guard-'+change]=cases17.episode(a,change,case,brand,change=change,
                    read=False if change=='missing-read' else 'full')
    return rows
def run(code):
    a=ex.load(code)
    return normalize(dict(questions=questions(a),numbers=numbers(a)))
