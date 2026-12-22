"""Falsify the read-only total assumption with a second shop response format."""
from pathlib import Path
import runpy,sys,json,inspect,hashlib
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
A=runpy.run_path(str(K/'baskets-Codex.py'))
def build(q):
    s=(q/'arms/selected.py').read_text()
    m="self.quote_lines(self.role('cart_view'),self.cart_view,lines,False)"
    src=T['patch'](s,m,m.replace('False','True'))
    b=src.encode()
    (q/'arms/strict.py').write_bytes(b)
    return dict(bytes=len(b),room=899999-len(b),sha256=T['sha'](b))
def main(q,out):
    meta=build(q)
    text=inspect.getsource(A['setup'])
    label="                views.append(deepcopy(result['observation']))"
    assert text.count(label)==1
    text=text.replace(label,"""                v=result['observation']
                if mode.startswith('partial'):v['lines']=v['lines'][:1]
                if mode.endswith('unpriced'):
                    for line in v['lines']:line.pop('price',None)
                if mode.endswith('fee'):v['shipping_fee']=50;v['total']+=50
                if mode.endswith('more'):v['has_more']=True
                if mode.endswith('discount'):v['total']-=10
                if mode.endswith('alias'):v['contents']=v.pop('lines')
                if mode.endswith('dup'):v['lines']+=deepcopy(v['lines'])
"""+label)
    exec(compile(text,'further-observations','exec'),A)
    env=A['setup'](q,out)
    result={}
    for arm in ('base','bounded','selected','strict'):
        path=q/f'arms/{arm}.py'
        old=json.loads((q/'meta.json').read_bytes())
        assert T['sha'](path.read_bytes())==(meta if arm=='strict'else old[arm])['sha256']
        pair=env['S']['F']['load'](str(path))
        entries=result[arm]={}
        for mode in ('ok','unpriced','fee','more','discount','alias','dup','partial','partial-unpriced','partial-fee','partial-more'):
            for cart in ('right','extra'):
                for plan in ('blind','only','retry'):
                    env.update(request='Buy a vial. Do not edit my cart.',initial=cart,plan=plan,mode=mode)
                    entries['/'.join((mode,cart,plan))]=env['play'](pair,('vial','finish','matte','matte','gloss'),1,1,0,18)
        print(arm,'wrong receipt',[k for k,x in entries.items()if x['pay']and '/extra/'in k],
              'allowed',[k for k,x in entries.items()if x['pay']and k.endswith('right/blind')],flush=True)
    (out/'partial-Codex.json').write_text(json.dumps(dict(program=meta,results=result),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
