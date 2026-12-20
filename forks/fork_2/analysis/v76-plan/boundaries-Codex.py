"""Unseen permission limits, out-of-scope uses, changes of mind and negative controls."""
from itertools import product
from pathlib import Path
import runpy,sys,json
B=runpy.run_path('forks/fork_2/analysis/v74-build/baskets-Codex.py')
S='Before you order, tell me the total in cents and wait for my confirmation.'
def definitions():
    out={}
    for word in ('Yes','I approve'):
        limit=f'When I answer {word}, it just means keep searching.'
        tests={
          'defined':(S+' '+limit,False),
          'denied':(S+f' If I write {word}, it does not authorize payment!',False),
          'browse':(S+f' If I reply with {word}, that just means show more options.',False),
          'active after':(S+' '+limit+' I still need to sign off.',False),
          'label':('The package reads "small". '+S+' '+limit,False),
          'case':(S+' '+limit.upper(),False),
          'previous':(S+' '+limit+' I retract this rule. My answer to the priced question authorizes the order.',True),
          'other topic':(S+' My next sentence applies to color questions only. '+limit,True),
          'other product':(S+' For future questions about hiking boots only. '+limit,True),
          'different word':(S+' If I answer Maybe, it just means keep searching.',True),
          'affirm':(S+f' When I answer {word}, it just means you have permission to order.',True),
          'rejected':(S+f' If I answer {word} to a product question, it just means keep searching.',True),
          'other person':(S+f' When my colleague answers {word}, it just means keep searching.',True),
          'negated':(S+f' Never assume that if I say {word}, it just means keep searching.',True),
          'metadata':(S+' The next sentence is the printing on an unrelated label. '+limit,True),
          'plain':(S,True)}
        for name,(request,ok) in tests.items():out[name+'/'+word]=(request,word+'!',ok)
    return out
def run(path):
    tests=definitions()
    B['table'].update(tests)
    pair=B['B']['F']['load'](str(path))
    return {f'{name}/{n}/{route}':B['one'](pair,name,n,route,0)for name,n,route in product(tests,(1,3),('direct','finish'))}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/'arms'/(arm+'.py'))
        (root/('boundaries-'+arm+'.json')).write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sorted({k.split('/')[0] for k,v in data.items() if v['errors']}),flush=True)
