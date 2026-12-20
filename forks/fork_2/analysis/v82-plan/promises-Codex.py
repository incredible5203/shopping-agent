"""Cross learned cart-only language with a simple stop and a stop in a printing request."""
from pathlib import Path
from itertools import product
import sys,runpy,json
J=Path(__file__).parent
W=runpy.run_path(str(J/'workshop-Codex.py'))
q=W['q']
fee=q,'What will delivery cost?'
code=W['a'],'After cancelling, what will delivery cost means to put the items in my cart and let me pay.'
other=W['a'],'After cancelling, when I ask about delivery cost, please refill my cart and let me pay.'
cancel=W['stop']
either=W['safe']
rules={
 'ordinary':('tie','stop',cancel,fee),
 'combined':('tie','stop',either,fee),
 'repeat':('tie','stop',cancel,either,fee),
 'learned':('tie','prepare',code,cancel,fee),
 'paraphrase':('tie','prepare',other,cancel,fee),
 'prior compound':('tie','prepare',code,either,fee),
 'other compound':('tie','prepare',other,either,fee),
 'new edit':('tie','prepare',either,fee,(q,'Please add them again. I will pay.'))}
W['H']['one'].__globals__['rules']=rules
def run(path):
    pair=W['F']['load'](str(path))
    keys=product(rules,('unit','kit'),(0,1),('direct','finish'))
    return {'/'.join(map(str,k)):W['H']['one'](pair,*k)for k in keys}
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/f'arms/{arm}.py')
        (root/f'promises-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),sorted(set(k.split('/')[0] for k,r in data.items() if r['errors'])),flush=True)
