"""Vary the remainder of an instruction independently of the first matching field."""
from pathlib import Path
import sys, itertools
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import variants39 as base
import products
from fresh import *
def requests(field):
    alias={'glaze':'surface finish','closure':'fastening','weave':'fabric pattern'}[field]
    return {
        'alias-before':f'Find out my {alias} preference too. Ask me about color.',
        'alias-after':f'Ask me about color. Find out the {alias} I would like.',
        'alias-topic':f'Ask me about color. Ask about the {alias} too.',
        'alias-question':f'Which {alias} suits me? Ask me about color.',
        'alias-extra':f'Ask me about my {field}. Get my choice of hue.',
        'alias-comma':f'Ask me about color, plus my preferred {alias}.',
        'direct':f'Ask me about my {field} before ordering.',
        'indirect':f'Find out which {field} I need, so ask me first.',
        'comma':f'Ask me about color, and include {field} in that same question.',
        'period':f'Ask me about color. In the same question include {field}.',
        'correction':f'Ask me about color, I mean {field}.',
        'before':f'Ask me about color before checking my {field} preference with me.',
        'both':f'Ask me about color and {field}.',
        'reverse':f'Ask me about {field}, and include color in that question.',
        'indirect-extra':f'Find out which color I need and include {field} when you ask me.',
        'earlier':f'Include {field} in the same question. Ask me about color.',
    }
def one(m,prod,style,flip,tolerance,reply=0):
    field=prod[1]
    text=requests(field)[style]
    def watch(mod,sid,**kw):
        def edit(s):
            kw['edit'](s)
            start=f'Ask me about my {field} before ordering.'
            assert s['query'].count(start)==1
            s['query']=s['query'].replace(start,text)
        r=h.run_one(sid,source=str(A),module=mod,stub_class=kw['stub_class'],edit=edit,keep=True)
        assert not r['crashes'] and r['steps']<=r['max_steps'] and r['messages']==1
        msgs=[e for e in r['log'] if 'would you like for' in str(e['args'])]
        assert len(msgs)==1, r['log']
        q=next(iter(msgs[0]['args'].values()))
        f=r['final'] or {}
        covered=field in q and (style in ('direct','indirect','correction') or 'color' in q)
        return dict(request=text,question=q,reply=str(msgs[0]['observation']),covered=covered,observed=r['need_disclosed'],grade=r['grade'],
            end=f.get('decision','open'),lines=json.dumps(f.get('lines',{}),sort_keys=True),amount=f.get('total',''),steps=r['steps'],
            contacts=r['messages'],calls=r['model_calls'],cost=r['stub_cost'],seconds=r['fake_seconds'],
            actions=sha(json.dumps([(e['tool'],e['args']) for e in r['log']],sort_keys=True).encode())[:20])
    with patch.object(products,'record',watch):
        return dict(style=style,**products.one(m,prod,0,reply,flip,tolerance))
def group(arm):
    m=load(arm)
    rs=[dict(arm=arm,**one(m,*p)) for p in itertools.product(products.PRODUCTS,requests('glaze'),range(2),range(2),range(2))]
    print(arm,Counter((r['style'],r['grade'],r['covered']) for r in rs),flush=True)
    return rs
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    sys.path.insert(0,str(HERE))
    import bounded,store
    store.trial=bounded.trial
    base.OUT=HERE
    with ProcessPoolExecutor(3) as pool:
        write('scope.csv',sum(pool.map(group,['B','T','L','U','W','K']),[]))
