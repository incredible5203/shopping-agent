"""Re-run the prior v85 quantity-delta shop and all historical cancellation variants."""
from pathlib import Path
from itertools import product
import runpy,sys,json
S=runpy.run_path('forks/fork_2/analysis/v85-reassessment/shop-Codex.py')
G=S['g']
def check(root,arm):
    pair=G['F']['load'](str(root/f'arms/{arm}.py'))
    out={}
    for n,(f,m,idx,rev,r)in enumerate(product(S['forms'],S['modes'],range(3),(0,1),('direct','finish'))):
        out['/'.join(map(str,(m,f,idx,rev,r)))]=S['visit'](pair,f,m,idx,rev,r)
    for i,c in enumerate(('Cancel my purchase.','Cancel my order.','Please cancel my order.','Call off my order.','Abort this purchase.')):
        S['modes']['cancel']=('friend tie',False,(S['P']['q'],c))
        for f,rev,r in product(S['forms'],(0,1),('direct','finish')):
            out['/'.join(map(str,('wording',f,i,rev,r)))]=S['visit'](pair,f,'cancel',0,rev,r)
    S['modes']['cancel']=('friend tie',False,S['P']['cxl'])
    (root/f'prior-{arm}.json').write_text(json.dumps(out,sort_keys=True))
    for mode in ('allowed','above','no_grant','cancel','wording'):
        rows=[v for k,v in out.items()if k.split('/')[0]==mode]
        print(arm,mode,len(rows),sum(not r['errors']for r in rows),sum(len(r['edits'])for r in rows),sum(r['public']['attempts']for r in rows),flush=True)
    return out
if __name__=='__main__':
    assert __debug__
    root=Path(sys.argv[1])
    baseline=check(root,'control')
    for arm in sys.argv[2:]:
        data=check(root,arm)
        for k,r in data.items():
            if k.split('/')[0]in('cancel','wording'):assert not (r['errors']or r['edits']or r['public']['attempts'])
            else:assert r==baseline[k]
