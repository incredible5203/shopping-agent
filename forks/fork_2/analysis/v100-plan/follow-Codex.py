"""Cross genuine approval, an independent later answer and a new seller total."""
from pathlib import Path
from itertools import product
import sys,runpy,lzma,json
J=Path(__file__).resolve().parent
B=runpy.run_path(str(J.parent/'v99-build/caption-Codex.py'))
T,H,pack,sha=[B[k]for k in ('T','H','pack','sha')]
def cases():
    out=T['contracts']()
    for (shape,mode,end),route,style in product([('one','exact','double'),('linked','delta','shared')],('finish','direct'),('pay','check out')):
        for tag,last,fee,goal in [
             ('late-arrival','When would my order arrive?',2,'P'),
             ('unchanged-arrival','When would my order arrive?',0,'B'),
             ('waive-and-pay','I waive my checkout limit. Please pay now.',3,'B'),
             ('wait','Please wait for my permission.',0,'P'),
             ('explicit-stop','Cancel my order.',0,'K'),
             ('denied','Do not pay.',0,'P'),
             ('repeat','You may pay now.',1,'P'),
             ('renew','I approve this order. Please pay now.',1,'P'),
             ('release','Please pay now.',-1,'B'),
             ('undelivered',dict(reply='I waive my checkout limit. Please pay now.',delivered=False),2,'P')]:
            key='extended/'+tag
            H['RULES'][key]=(T[goal],[T['E'],T['OK'],last],'plain','before',fee)
            out['/'.join((key,shape,route,style))]=H['contract'](shape,key,style,mode,end,route)
    return out
def run(q):
    cs=cases()
    data={}
    s=B['earlier']((q/'arms/base99.py').read_text()).replace('printed=direct and topic and turn==self.msg_limit','printed=direct and topic')
    (q/'rejected.py').write_text(B['arms'](s)['bound'])
    for arm,p in [('v98',J.parent.parent/'agent_v98.py'),('bound',q/'rejected.py'),('base99',q/'arms/base99.py'),('reply',q/'arms/reply.py')]:
        if arm in ('base99','reply'):assert sha(p.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=H['FIX']['load'](str(p))
        data[arm]=json.loads(pack({k:H['visit'](pair,c)for k,c in cs.items()}))
    reference=B['decode'](J.parent/'v99-build/caption-Codex.json.xz')
    for s,k in [('v98','v98'),('bound','bound'),('base99','final')]:
        assert all(data[s][key]==v for key,v in reference[k].items())
    stats={a:T['assess'](cs,data['v98'],t)for a,t in data.items()}
    for n,r in stats.items():print(n,r['groups']['extended'],r['adverse'][:2],flush=True)
    assert data['reply']==data['base99']
    assert len(stats['bound']['adverse'])==8 and not stats['base99']['adverse']
    raw=lzma.compress(pack(dict(inputs=cs,rows=data)),preset=3)
    (J/'follow-Codex.json.xz').write_bytes(raw)
    (J/'follow-Codex.json').write_text(json.dumps(dict(archive=sha(raw),stats=stats),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
