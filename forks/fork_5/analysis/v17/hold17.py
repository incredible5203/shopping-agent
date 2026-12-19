"""Additional purchase interfaces first exercised after fixing the release digest."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build17 as b
from core17 import ex,normalize,orders15,patch
from cases17 import episode
from measure17 import stats

CASES={
    'single':('Hazel','cream','hazel','hazel',[2]),
    'other-key':('Hazel','cream','hazel','hazel',[2]),
    'error':('Hazel','cream','hazel','hazel',[]),
    'status':('Hazel','cream','hazel','hazel',[]),
    'wrapped':('Hazel','cream','hazel','hazel',[2]),
    'with-comma':('Hazel','cream','hazel','hazel',[2]),
    'two-fields':('Hazel','cream','hazel','hazel',[]),
    'different-field':('Hazel','cream','hazel','hazel',[]),
    'full':('Pale sand!','sand','pale sand','sand',[2]),
    'compound':('Pale sand.','pale sand / ocean','pale sand','pale sand',[2]),
    'case':('PALE SAND!','Pale Sand','sand','sand',[1]),
    'series':('Edition 43.','edition','edition 43','edition',[2]),
    'series-absent':('Edition 43.','edition','edition 44','edition',[]),
    'decimal':('Edition 4.3.','edition','edition 4.3','edition',[2]),
    'polite':('Hazel please.','cream','hazel','hazel',[2]),
    'change':('No cream, only hazel.','cream','hazel','cream',[2]),
    'unavailable':('No cream, only hazel.','cream','hazel and cream','cream',[]),
    'exclude':('No cream.','cream','hazel','no cream',[2]),
    'list':('Avoid cream or hazel.','cream','hazel','avoid cream or hazel',[]),
    'no-stock':('Pale sand.','sand','pale sand','sand',[]),
    'limit':('Pale sand.','sand','pale sand','sand',[]),
    'denied':('Pale sand.','sand','pale sand','sand',[]),
    'stale':('Pale sand.','sand','pale sand','sand',[]),
}
QUESTIONS={'with-comma':'For my order, which finish would you like?',
           'two-fields':'Which finish or weight would you like?',
           'different-field':'Which weight would you like?'}
def one(a,key):
    original=orders15.p.setup
    def setup(agent,cfg):
        q=original(agent,cfg)
        send=q.send
        def ask(batch,*args,**kwargs):
            if key in QUESTIONS and not q.msg_used:
                batch=[(1,'finish',QUESTIONS[key])]
            return send(batch,*args,**kwargs)
        q.send=ask
        return q
    mode={'other-key':'reply','error':'error','status':'status','wrapped':'nested'}.get(key,'value')
    brand='Coastal Supply' if key in ('single','other-key','with-comma','wrapped','polite','change') else 'J'
    mutate={'no-stock':'stock','limit':'expensive'}.get(key)
    with patch.object(orders15.p,'setup',setup):
        return episode(a,key,CASES[key],brand,True,mode,False if key=='stale' else 'full',mutate)
def run(code):
    a=ex.load(code)
    return normalize({k:one(a,k) for k in CASES})
def check(code):
    groups={'v16':run(b.plan.SOURCE.decode()),'v17':run(code)}
    report={k:stats(groups['v16'],v,'independent') for k,v in groups.items()}
    for k,row in report.items():print(k,row['correct'],row['wrong'],row['loss'],row['new_wrong'],flush=True)
    return dict(scores=report,results=groups)
