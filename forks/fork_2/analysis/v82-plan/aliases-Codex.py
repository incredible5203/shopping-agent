"""Cross all actor and positive delivery aliases already recognized by the frozen failure reader."""
from pathlib import Path
from itertools import product
import sys,runpy,json
J=Path(__file__).parent
C=runpy.run_path(str(J/'contacts-Codex.py'))
rules={}
q,tag,fee=C['q'],C['tag'],C['fee']
for field in ('role','sender','author','speaker','from_role'):
    for actor,goal in [('buyer','buy'),('customer','buy'),('merchant','prepare')]:
        rules[field+' '+actor]=('tie',goal,tag,fee,(q,{field:actor,'reply':'Go ahead.'}))
        if goal=='buy':rules[field+' '+actor+' ceiling']=('low','prepare',tag,fee,(q,{field:actor,'reply':'Go ahead.'}))
for field in ('delivered','sent','ok','success'):
    for value in (True,False):
        rules[f'{field} {value}']=('tie','buy'if value else'prepare',tag,fee,(q,{field:value,'reply':'Please pay now.'}))
rules['contradiction']=('tie','prepare',tag,fee,(q,dict(reply='I approve.',speaker='buyer',sender='store')))
rules['buyer failed']=('tie','prepare',tag,fee,(q,dict(reply='Go ahead.',ok=False,author='customer')))
C['H']['one'].__globals__['rules']=rules
def run(path):
    pair=C['W']['F']['load'](str(path))
    keys=product(rules,('kit',),(0,),('direct','finish'))
    return {'/'.join(map(str,k)):C['H']['one'](pair,*k)for k in keys}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/f'arms/{arm}.py')
        (root/f'aliases-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),sorted(set(k.split('/')[0] for k,r in data.items() if r['errors'])),flush=True)
