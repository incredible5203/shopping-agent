"""Independent comparison against the archived v4 records and public controls."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matrix5 as m
from matrix5 import o,t,d,f,c,w
from follow5 import FINAL
sys.path.insert(0,str(o.HERE.parent/'v4'))
import exercise4 as x, public_checks4 as pub, archive5

def checks(flags):
    a=t.load(flags)
    known=o.read('../v4/checks.json')
    latest=o.earlier.read('decision.json')
    early=o.earlier.read('matrix.json')
    groups={
        'later':lambda:f.m.probes(a),
        'episodes':lambda:d.episodes.episodes(a),
        'fresh':lambda:{key:d.run(a,key) for key in d.ALL},
        'multi':lambda:f.m.multi(a),
        'limits':lambda:{key:f.limits.special(a,key) for key in early['limits']},
        'extra':lambda:w.additional.challenge(a),
        'repair':lambda:f.restored(a),
    }
    out={}
    for name,run in groups.items():
        rows=d.e.normalized(run())
        ref=known['entrypoint'][name]['matched_records']
        previous=d.one(latest[name],f.FINAL) if name in latest else d.one(early[name],f.PRE)
        assert rows.keys()==ref.keys()==previous.keys()
        hashes={k:o.sha(o.encode(r).encode()) for k,r in rows.items()}
        assert ref=={k:o.sha(o.encode(r).encode()) for k,r in previous.items()}
        out[name]=dict(cases=len(rows),sha256=o.sha(o.encode(hashes).encode()),
                       differs={k:v for k,v in rows.items() if hashes[k]!=ref[k]})
        print(name,len(rows),list(out[name]['differs'])[:15],file=sys.stderr,flush=True)
    for name,run in [('roles',lambda:c.aliases(a)),('paths',lambda:{k:c.branch(a,k) for k in latest['paths']}),
                     ('recheck',lambda:{k:x.recheck4.probe(a,k) for k in known['recheck']}),
                     ('contact',lambda:f.revisit(a)),('branches',lambda:d.focused(a)),
                     ('prior',lambda:d.regress(a)),('boundaries',lambda:x.boundaries(a))]:
        rows=d.e.normalized(run())
        assert rows==known[name],name
        out[name]=dict(cases=len(rows),sha256=o.sha(o.encode(rows).encode()))
    return out

def raw():
    code=t.trial(FINAL).encode()
    src=SimpleNamespace(read_bytes=lambda:code)
    with patch.object(x,'load',lambda path:d.load(path.read_bytes().decode())):
        values=pub.verify(src)
    known=o.read('../v4/raw.json')
    known['client']['candidate']=o.sha(code)
    assert values==known
    agents={flags or 'v4':t.load(flags) for flags in ('','T','P','RNU',FINAL)}
    archive=archive5.observe(agents)
    return dict(control=o.pin(),proxy_and_archive=values,repeated=archive)

def study():
    return dict(control=o.pin(),workers={flags or 'v4':checks(flags) for flags in ('',FINAL)})

if __name__=='__main__':
    assert __debug__
    print(o.encode(raw() if '--raw' in sys.argv else study()),end='')
