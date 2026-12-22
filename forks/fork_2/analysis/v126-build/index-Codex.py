"""Refresh the static dependency indexes on the numbered file, with matching run observations."""
from pathlib import Path
import runpy,lzma,json,sys,inspect
J=Path(__file__).resolve().parent
F=J.parent.parent
D=J.parent/'v94-dependencies'
H=J
G=runpy.run_path(str(D/'graph-Codex.py'))
L=runpy.run_path(str(D/'flow-Codex.py'))
I=runpy.run_path(str(D/'inventory-Codex.py'))
def build(write):
    source=(Path(sys.argv[1])).read_text()
    assert G['digest'](source.encode())=='cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246'
    g=runpy.run_path(str(J.parent/'v119-plan/aliases-Codex.py'))['index'](source)
    # The profile observes all fields identified by either spelling of getattr.
    assert g['fields'].keys()==G['index'](source)['fields'].keys()
    get=lambda:g
    G['query'].__globals__['read']=get
    L['G'].update(read=get,T=dict(base=source))
    flow=L['build']()
    fields=G['classify'](g)
    assert 'Loom.cart_rule'in fields
    for name,obj,stats in [('graph',g,G['metrics'](g)),('flow',flow,L['summary'](flow))]:
        raw=G['pack'](obj)
        stats['sha256']=G['digest'](raw)
        f=J/(name+'-Codex.json.xz')
        if write:
            f.write_bytes(lzma.compress(raw,preset=3))
            f.with_suffix('').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
        assert raw==lzma.decompress(f.read_bytes()) and json.loads(f.with_suffix('').read_bytes())==stats
        print(name,stats)
    body=inspect.getsource(I['build']).replace("['base93']","['selected']").replace("J/'trace-","H/'trace-").replace("J/'components-","H/'components-").replace('len(sys.argv)==1','write')
    env=dict(I,G=dict(G,read=get),J=J,D=D,H=H,write=write)
    exec(compile(body,'v126-index','exec'),env)
    env['build']()
if __name__=='__main__':build('--check' not in sys.argv)
