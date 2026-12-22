"""Measure the cost of pausing on missing delivery evidence or a nonfinal price answer."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
U=runpy.run_path(str(J/'full-Codex.py'))
G,D,H,X,pack,sha,read=[U[k]for k in ('G','D','H','X','pack','sha','read')]
category=runpy.run_path(str(J.parent/'v96-plan/overlap-Codex.py'))['category']
def trials(src):
    yield 'guard',src
    for name,key,value in [
      ('fee','(self.cart_view is not None or self.cart_lines)and not(self.current_view()and self.free_shipping(self.cart_view))','not(self.current_view()and self.free_shipping(self.cart_view))'),
      ('fixed','if tn==self.msg_limit:self.cart_pause=True','self.cart_pause=True')]:
        assert src.count(key)==1
        yield name,src.replace(key,value)
def capture(q):
    from tempfile import TemporaryDirectory
    path=q/'arms/guard.py'
    assert sha(path.read_bytes())==read(q/'meta.json')['guard']['sha256']
    m,cs,_=D['K']['panel']('boundary')
    groups={'conditional':(m,{k:c for k,c in cs.items()if c['script']=='conditional'})}
    for n in ('early','staged'):
        selected={}
        for k,c in sorted(G['fresh'](n=='early').items()):
            selected.setdefault((c['script'],c['policy'],c['route'],c['mode'],c['shape']), (k,c))
        groups[n]=(G['R']['visit'],dict(selected.values()))
    data={}
    for arm,s in trials(path.read_text()):
        with TemporaryDirectory()as root:
            a=Path(root)/'agent.py'
            a.write_text(s)
            pair=H['load'](str(a))
            result=data[arm]=dict(program=sha(a.read_bytes()),rows={})
            for n,(m,cases)in groups.items():
                observations=result['rows'][n]={}
                for k,c in cases.items():
                    r=H['visit'](m,pair,c)
                    if n=='conditional':
                        e=category(c,r)
                        errors=[]if e=='correct'else[e]
                    else:errors=sorted(G['errors'](c,r))
                    observations[k]=dict(errors=errors,observed=sha(pack(r)),paid=r['result']['paid'],edits=len(r['result']['writes']),
                        end=r['result']['end'],roles=[a['role']for a in r['actions']])
                print(arm,n,len(cases),flush=True)
    return lzma.compress(pack(dict(inputs={n:cs for n,(m,cs)in groups.items()},data=data)),preset=3)
def score(blob):
    d=json.loads(lzma.decompress(blob))
    stats={}
    for a,r in d['data'].items():
        by=stats[a]={}
        for n,g in r['rows'].items():
            b=d['data']['guard']['rows'][n]
            assert g.keys()==b.keys()==d['inputs'][n].keys()
            s=by[n]=Counter()
            for k,t in g.items():
                x=b[k]
                e,f=set(x['errors']),set(t['errors'])
                s.update(n=1,correct=not f,gain=bool(e and not f),lost=bool(f and not e),new=bool(f-e),changed=t!=x,
                  edits=t['edits'],valid=bool(t['paid']and not f),lost_payment=bool(x['paid']and not e and not t['paid']),unfinished=not t['end'])
            print(a,n,s)
    return dict(archive=sha(blob),programs={a:r['program']for a,r in d['data'].items()},stats=stats)
if __name__=='__main__':
    dst=J/'edits-Codex.json.xz'
    if len(sys.argv)>1:
        blob=capture(Path(sys.argv[1]))
        info=score(blob)
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
    assert score(dst.read_bytes())==read(dst.with_suffix(''))
