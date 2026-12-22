"""Post-freeze counterfactuals for cart direction, approval lifetime, stale display and episode-local state."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
R,once,P=T['R'],T['once'],T['P']
S=runpy.run_path(str(K.parent/'v119-architecture/sellers-Codex.py'))
def build(q,out):
    base=(K.parents[1]/'agent_v122.py').read_bytes()
    assert R['sha'](base)==T['PIN']and base==(q/'arms/base.py').read_bytes()
    m=json.loads((q/'meta.json').read_text())
    s=(q/'arms/share.py').read_text()
    assert R['sha'](s.encode())==m['share']['sha256']
    body=base.decode()
    guard=next(line for line in body.splitlines()if "and any(args.get(k)=='add'"in line and 'self.cart_moves'not in line)
    head,predicate=guard.split(" and any(args.get(k)=='add'")
    rest="any(args.get(k)=='add'"+predicate[:-1]
    empty=once(s,guard,head+" and ("+rest+"or self.current_view()and self.cart_view.get('lines')==[]):")
    blind=once(s,guard,head+":")
    renew=once(s," and':'not in req and not self.needs_now():self.renewed=tn",":self.renewed=tn")
    local=once(s,"        self.rows_rev+=1\n","        self.rows_rev+=1\n        self.read_cache.clear()\n")
    (out/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for name,v in [('base',body),('empty',empty),('blind',blind),('renew',renew),('flush',local)]:
        b=v.encode()
        compile(b,name,'exec')
        (out/'arms'/(name+'.py')).write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
    (out/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
def witnesses(q,out):
    rows={}
    for arm in ('base','combined'):
        path=q/'arms'/(arm+'.py')
        assert R['sha'](path.read_bytes())==json.loads((q/'meta.json').read_text())[arm]['sha256']
        pair=S['A']['FIX']['load'](str(path))
        v=rows[arm]=dict(cache=S['cache'](pair),carry=S['carry'](pair))
        assert 'plastic'in v['cache']['after_clear'] and v['cache']['old_revision']<v['cache']['now']
        print(arm,'spelling changed',v['carry']['isolated']!=v['carry']['after_join'])
    assert rows['base']==rows['combined']
    R['save'](out,'stale',rows,dict(arms=list(rows),changed=rows['base']['carry']['isolated']!=rows['base']['carry']['after_join']))
if __name__=='__main__':
    q,d,out=map(Path,sys.argv[1:])
    build(q,d)
    witnesses(q,out)
