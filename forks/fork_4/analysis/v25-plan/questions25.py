"""Control the actual transmitted question while holding the receipt and listing fixed."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe25 as t
v=t.v
p=t.p
def questions(a):
    rows={}
    original=a.Runtime.act
    def ask(q,name,args):
        if name==q.ask_tool:
            assert set(args)=={'message'}
            args=dict(message=wording)
        return original(q,name,args)
    with patch.object(a.Runtime,'act',ask):
        for kind,wording in dict(open='Which fabric should the jacket have?',confirm='Would you like linen fabric?',
                propose='Is linen the fabric you want?',wrong='Would you like rayon fabric?',implicit='Does this fabric work for you?',
                two='Would you like linen or wool fabric?').items():
            answers=dict(yes='Yes.',please='Yes please!',blank='',name='Linen.',other='Wool.',switch='Wool instead.',
                         no='No.',thanks='Thanks.',command='Do not order.',normal='For jackets, I want linen.')
            good={'name','normal'}|({'yes','please'} if kind in ('confirm','propose') else set())
            ambiguous={'thanks'}|({'yes','please'} if kind=='implicit' else set())
            report=t.h.garments(a,answers,lambda tag:'Linen',good,ambiguous,(11,16))
            for key,r in report.items():
                assert r['wire'][0]==['ask',dict(message=wording)],(key,r['wire'])
                rows[kind+'/'+key]=r
    return rows

def run(codes):
    report={}
    for code in ('base',*codes):
        file=v.write(code)
        rows=json.loads(json.dumps(questions(t.api['load'](file))))
        if code=='base':base=rows
        report[code]=dict(**v.c.info(file.read_text()),**p.compare(rows,base))
        if code=='base':report[code]['rows']=rows
    return report
if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True))
