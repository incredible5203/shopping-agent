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
    source=(F/'agent_v95.py').read_text()
    assert G['digest'](source.encode())=='3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82'
    g=G['index'](source)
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
    body=inspect.getsource(I['build']).replace("['base93']","['proof95']").replace("J/'trace-","H/'trace-").replace("J/'components-","H/'components-").replace('len(sys.argv)==1','write')
    env=dict(I,G=dict(G,read=get),J=J,D=D,H=H,write=write)
    exec(compile(body,'v95-index','exec'),env)
    env['build']()
if __name__=='__main__':
    if len(sys.argv)==1 or sys.argv[1]=='--check':build(len(sys.argv)==1)
    else:
        def load(name):return json.loads(lzma.decompress((J/(name+'-Codex.json.xz')).read_bytes()))
        if sys.argv[1]=='--flow':L['show'](load('flow'),sys.argv[2])
        else:
            G['query'].__globals__['read']=lambda:load('graph')
            print(json.dumps(G['query'](sys.argv[1]),indent=1))
