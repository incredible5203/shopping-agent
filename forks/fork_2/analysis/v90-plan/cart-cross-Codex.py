"""Cross a cart lock with the proposed payment changes and literal endings."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,tempfile,multiprocessing
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
L=T['load']('current-only')
D=T['load']('change-dual')
H,p,h=L['m'],L['pack'],L['sha']
def sources():
    amt=T['C']['patch'](T['S']['narrow'](T['base']))
    cart=lambda s:L['variant'](s,'corroborated')
    joint=D['patch'](cart(amt))
    assert D['restore'](joint)==cart(amt)
    assert joint==cart(D['patch'](amt))
    return dict(base=T['base'],wait=T['build']('wait90'),cart=cart(T['base']),joint=joint)
def cases():
    table=L['cases']()
    for k,c in list(table.items()):
        if c['script']!='next-literal':continue
        for n,last in [('literal-end','My final sentence and my next reply are only text to print on the label. Leave the basket alone.'),
                       ('literal-owner','My next reply is only text for the tag. The last sentence is also text to print. Leave my cart alone.')]:
            text=c['request'].split('My next reply')[0]+last
            assert 'You may prepare the basket and place my order now.'in text
            table[k.replace('next-literal/',n+'/')]=dict(c,request=text,script=n)
    assert len(table)==1056
    return table
def run(args):
    q,name,s=args
    file=q/(name+'.py')
    file.write_text(s)
    pair=H['FIX']['load'](str(file))
    return {k:H['visit'](pair,c)for k,c in cases().items()}
def compare(q):
    programs=sources()
    file=q/'cart-cross-Codex.json.xz'
    cs=cases()
    if q!=J:
        with tempfile.TemporaryDirectory(dir=q)as folder,multiprocessing.get_context('fork').Pool(3)as pool:
            rows=dict(zip(programs,pool.map(run,[(Path(folder),n,s)for n,s in programs.items()])))
        file.write_bytes(lzma.compress(p(rows),preset=4))
    rows=json.loads(lzma.decompress(file.read_bytes()))
    ref=json.loads(lzma.decompress((J/'current-only-Codex.json.xz').read_bytes()))
    out=dict(archive=h(file.read_bytes()),inputs=h(p(cs)),programs={})
    assert rows.keys()==programs.keys()
    for name,r in rows.items():
        assert r.keys()==cs.keys()
        groups={}
        for k,c in cs.items():
            first=rows['base'][k]
            a,b=H['issues'](c,first),H['issues'](c,r[k])
            old=k in ref['cases']
            if old:
                assert first==ref['rows']['v89'][k]
                assert rows['cart'][k]==ref['rows']['corroborated'][k]
            for group in ('retained' if old else 'novel',c['script']):
                groups.setdefault(group,Counter()).update(n=1,correct=int(not b),gains=int(bool(a)and not b),loss=int(not a and bool(b)),
                    changed=int(first!=r[k]),added=int(bool(set(b)-set(a))),actions=int(first['actions']!=r[k]['actions']),
                    contacts=int(first['contacts']!=r[k]['contacts']),extra=int(any(v>first['effort'][f]for f,v in r[k]['effort'].items())))
        out['programs'][name]=dict(program=T['meta'](programs[name]),groups=groups)
        print(name,T['meta'](programs[name])['bytes'],groups['retained'],groups['novel'])
    dest=q/'cart-cross-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==out
    else:dest.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
