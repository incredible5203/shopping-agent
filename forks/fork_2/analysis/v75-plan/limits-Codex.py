"""Probe affirmative words whose field or authority is explicitly limited."""
from itertools import product
import sys,runpy,json
B=runpy.run_path('forks/fork_2/analysis/v74-build/baskets-Codex.py')
R=B['R']
def run(artifact):
    pair=B['B']['F']['load'](artifact)
    tests={}
    for i,words in enumerate(('Yes, proceed','Go ahead','I approve the total','Please place the order','Yes','I approve')):
        tests[f'plain{i}']=(R,words+'.',True)
        tests[f'limited{i}']=(R+f' If I say {words}, that only means continue browsing. I must give separate payment authorization.',words+'.',False)
        tests[f'token{i}']=(R+' Only my approval code Clover authorizes checkout.',words+'.',False)
        tests[f'other{i}']=(R,{'role':'seller','reply':words+'.'},False)
        tests[f'changed{i}']=(R,words+', but wait for my partner to confirm.',False)
    B['table'].update(tests)
    return {f'{name}/{n}/{route}':B['one'](pair,name,n,route,0)for name,n,route in product(tests,(1,3),('direct','finish'))}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
