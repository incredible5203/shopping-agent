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
    source=(F/'agent_v106.py').read_text()
    assert G['digest'](source.encode())=='cb5cc75c338683b174f90f2c8bf77f1965cb3178d4690e59071d1851da3ee197'
    g=runpy.run_path(str(J.parent/'v98-plan/aliases-Codex.py'))['index'](source)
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
            f.write_bytes(lzma.compress(raw,preset=4))
            f.with_suffix('').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
        assert raw==lzma.decompress(f.read_bytes()) and json.loads(f.with_suffix('').read_bytes())==stats
        print(name,stats)
    body=inspect.getsource(I['build']).replace("['base93']","['basket106']").replace("J/'trace-","H/'trace-").replace("J/'components-","H/'components-").replace('len(sys.argv)==1','write')
    env=dict(I,G=dict(G,read=get),J=J,D=D,H=H,write=write)
    exec(compile(body,'v106-index','exec'),env)
    env['build']()
if __name__=='__main__':
    if len(sys.argv)==1 or sys.argv[1]=='--check':build(len(sys.argv)==1)
    else:
        def load(name):return json.loads(lzma.decompress((J/(name+'-Codex.json.xz')).read_bytes()))
        if sys.argv[1]=='--flow':L['show'](load('flow'),sys.argv[2])
        else:
            G['query'].__globals__['read']=lambda:load('graph')
            print(json.dumps(G['query'](sys.argv[1]),indent=1))
