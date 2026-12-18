"""Vary proposals and free questions with the same first word and current row."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import questions25 as h
v=h.v

def prompts(a):
    rows={}
    original=a.Runtime.act
    def ask(q,name,args):
        if name==q.ask_tool:
            assert set(args)=={'message'}
            args=dict(message=wording)
        return original(q,name,args)
    with patch.object(a.Runtime,'act',ask):
        for kind,wording in dict(open='What fabric do you need?',value='What about linen fabric?',
                propose='What do you think of linen fabric?',wrong='What about rayon fabric?',
                implied='What about this fabric?',second='Which fabric should I use? Is linen okay?',
                listed='Which fabric would you like, linen or wool?').items():
            answers=dict(yes='Yes.',please='Yes please!',blank='',name='Linen.',other='Wool.',switch='Wool instead.',
                         no='No.',thanks='Thanks.',command='Do not order.',normal='For jackets, I want linen.')
            good={'name','normal'}|({'yes','please'} if kind in ('value','propose','second') else set())
            ambiguous={'thanks'}|({'yes','please'} if kind=='implied' else set())
            report=h.t.h.garments(a,answers,lambda tag:'Linen',good,ambiguous,(10,15))
            for key,r in report.items():
                assert r['wire'][0]==['ask',dict(message=wording)],(key,r['wire'])
                rows[kind+'/'+key]=r
    return rows

if __name__=='__main__':
    with patch.object(h,'questions',prompts):
        print(json.dumps(h.run(sys.argv[1:]),sort_keys=True))
