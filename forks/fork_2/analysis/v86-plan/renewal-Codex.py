"""Probe whether accepting a recipient during the locked-price scan suppresses later grants."""
from pathlib import Path
import runpy,sys,json,lzma
from itertools import product
from collections import Counter
J=Path(__file__).parent
C=runpy.run_path(str(J/'coverage-Codex.py'))
g=C['shop']('explicit')
def exercise(root):
    # Buyer-labelled updates, all on the same initial prohibition. A prefilled order
    # admits no removal. The empty cart needs explicit edit and payment scope.
    rules={
      'same':(False,'You may edit my cart and pay now.','tie'),
      'synonym':(False,'Please refill my basket with everything on my list and place the order now.','tie'),
      'both':(False,'I changed my mind. Please put all the listed items in my cart and pay now.','tie'),
      'now':(False,'Please prepare the basket and check out.','tie'),
      'price':(False,'You may change the basket and pay now.','over'),
      'personal':(False,'You may change the basket. I will pay myself.','payer'),
      'keep':(True,'Pay for the current item without editing it.','tie'),
      'none':(True,'What would shipping cost?','protect'),
      'unpaid':(True,'Do not edit my basket. Do not pay.','protect')}
    visits={}
    for style,form,k,end in product(('absolute','delta'),g['FORMS'],rules,('direct','finish')):
        filled,text,rule=rules[k]
        if k=='keep' and form!='single':continue
        v=g['protocol'](style,form,rule,end)
        if rule!='protect':v['request']+=' Leave my cart alone.'
        if filled:
            v['initial']=v['desired']
            v['expected']['writes']=[]
        v['turns']=[(g['Q'],text)]
        visits['/'.join((style,form,k,end))]=v
    output={}
    for arm in ('control','single','multiple','attributed'):
        path=root/f'arms/{arm}.py'
        src=C['opening'](C['T']['base'],arm=='multiple') if arm in ('single','multiple')else C['T']['build'](arm)
        assert path.read_text()==src
        pair=g['FIX']['load'](str(path))
        rows=output[arm]={k:g['visit'](pair,v) for k,v in visits.items()}
        ref=output['control']
        for k in list(rows)[::-19]:assert rows[k]==g['visit'](pair,visits[k])
        print(arm,len(rows),sum(not r['errors'] for r in rows.values()),
            'gains',Counter(k.split('/')[2]for k,v in rows.items()if ref[k]['errors'] and not v['errors']),
            'losses',Counter(k.split('/')[2]for k,v in rows.items()if not ref[k]['errors']and v['errors']),
            'new errors',Counter(t for k,v in rows.items()for t in set(v['errors'])-set(ref[k]['errors'])),flush=True)
    (root/'renewal.json.xz').write_bytes(lzma.compress(json.dumps(dict(buyers=visits,rows=output),sort_keys=True).encode()))
if __name__=='__main__':exercise(Path(sys.argv[1]))
