"""Change only the number of available contacts in the held inscription cases."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
K=runpy.run_path(str(J.parent/'v99-build/caption-Codex.py'))
T,H,pack,sha=[K[k]for k in ('T','H','pack','sha')]
def run(q):
    cs=T['contracts']()
    old=K['decode'](J.parent/'v99-build/caption-Codex.json.xz')
    d={}
    for arm,path in [('v98',J.parent.parent/'agent_v98.py'),('base99',q/'arms/base99.py'),('reply',q/'arms/reply.py')]:
        if arm!='v98':assert sha(path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=H['FIX']['load'](str(path))
        cls=pair[0].Loom
        f=cls.read_limits
        def limits(ep,brief):
            f(ep,dict(brief,messages=brief['messages']+2))
            assert ep.msg_limit==brief['messages']+2
        cls.read_limits=limits
        try:d[arm]=json.loads(pack({k:H['visit'](pair,c)for k,c in cs.items()}))
        finally:cls.read_limits=f
    assert d['reply']==d['base99']
    stats={a:T['assess'](cs,d['v98'],t)for a,t in d.items()}
    for k,t in d['base99'].items():assert t['contacts']==old['final'][k]['contacts']
    raw=lzma.compress(pack(d),preset=3)
    (J/'headroom-Codex.json.xz').write_bytes(raw)
    (J/'headroom-Codex.json').write_text(json.dumps(dict(archive=sha(raw),stats=stats),sort_keys=True,indent=1)+'\n')
    print(stats['base99']['total'])
if __name__=='__main__':run(Path(sys.argv[1]))
