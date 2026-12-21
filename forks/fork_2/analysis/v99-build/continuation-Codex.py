"""Cross genuine approval, an independent later answer and a new seller total."""
from pathlib import Path
from itertools import product
import sys,runpy,lzma,json
J=Path(__file__).resolve().parent
B=runpy.run_path(str(J/'caption-Codex.py'))
T,H,pack,sha=[B[k]for k in ('T','H','pack','sha')]
from functools import lru_cache
@lru_cache(None)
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
def verify(d):
    cs=cases()
    assert d['inputs']==json.loads(pack(cs))and len(cs)==528
    data=d['rows']
    assert set(data)=={'v98','bound','base99'}
    reference=B['decode'](J/'caption-Codex.json.xz')
    stats={}
    for s,k in [('v98','v98'),('bound','bound'),('base99','final')]:
        assert all(data[s][key]==v for key,v in reference[k].items())
        stats[s]=T['assess'](cs,data['v98'],data[s])
    assert len(stats['bound']['adverse'])==8 and all(k.startswith('extended/wait/')for k in stats['bound']['adverse'])
    assert not stats['base99']['adverse']and not stats['base99']['higher']
    assert not stats['base99']['total']['lost']and not stats['base99']['total']['added']
    assert all(not data['base99'][k]['result']['paid']for k in stats['bound']['adverse'])
    return stats
def check():
    file=J/'continuation-Codex.json.xz'
    return json.loads(pack(dict(archive=sha(file.read_bytes()),stats=verify(B['decode'](file)))))
def run(src):
    cs=cases()
    s=src.read_text()
    assert sha(s.encode())=='8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a'
    bound=B['arms'](B['earlier'](s).replace('printed=direct and topic and turn==self.msg_limit','printed=direct and topic'))['bound']
    assert sha(bound.encode())=='a8580b807c2c3a0783c23808137770d0bbd73842350520653163b003cf83de89'
    import tempfile
    with tempfile.TemporaryDirectory()as name:
        f=Path(name)/'rejected.py'
        f.write_text(bound)
        data={}
        for arm,p in [('v98',J.parent.parent/'agent_v98.py'),('bound',f),('base99',src)]:
            pair=H['FIX']['load'](str(p))
            data[arm]={k:H['visit'](pair,c)for k,c in sorted(cs.items(),reverse=True)}
    return json.loads(pack(dict(inputs=cs,rows=data)))
if __name__=='__main__':
    d=run(Path(sys.argv[1]))
    stats=verify(d)
    f=J/'continuation-Codex.json.xz'
    if '--capture'in sys.argv:
        f.write_bytes(lzma.compress(pack(d),preset=3))
        f.with_suffix('').write_text(json.dumps(check(),sort_keys=True,indent=1)+'\n')
    assert d==B['decode'](f)
    print(stats['base99']['groups']['extended'])
