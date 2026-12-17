"""Exercise stock and approval jointly, serialize only the observations needed for comparison."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
import joint

HERE=v.HERE
OLD=v.e.PREV
P=v.P
read=v.read
digest=v.digest


def invoke(script,*args):
    return json.loads(subprocess.check_output([sys.executable,'-IB',str(script),*map(str,args)]))


def approval(path):
    api=runpy.run_path(str(HERE/'approval/probe.py'))
    a=api['events'].load(path)
    groups={key:api[fn](a) for key,fn in [('entry','entries'),('seeded','seeded'),('ending','ending')]}
    return dict(sha256=a.source_digest,**{k:api['digest'](r) for k,r in groups.items()})


def prior(path):
    api=runpy.run_path(str(v.Z/'correction/procedures.py'))
    rows=api['exercise'](path)
    pair=runpy.run_path(str(P/'approval/pairing.py'))['run'](path)
    probe=api['probe']
    a=api['review'].load(path)
    group=dict(entry=probe.entry(a),seeded=probe.cases(a),prior_attempt=probe.prior_attempt(a))
    return dict(sha256=a.source_digest,old_approval=digest(group),old_currency=digest(pair),
                old_procedures=digest(rows))


def group(folder,names,recordings,final):
    paths={name:v.write(folder,name) for name in names}
    events=invoke(P/'approval/events.py',*paths.values())
    def evaluate(name):
        path=paths[name]
        stock=invoke(HERE/'stock/probe.py',path)['arms']['candidate']
        entry=invoke(HERE/'stock/entry.py',path)['candidate']
        cross=invoke(HERE/'stock/cross.py',path)['candidate']
        mixed=invoke(__file__,'--approval',path)
        grants=invoke(__file__,'--prior',path)
        ev=events[str(path)]
        pin=sha256(path.read_bytes()).hexdigest()
        assert all(r['sha256']==pin for r in (stock,entry,cross,mixed,grants,ev))
        out=dict(sha256=pin,approval=mixed,prior=grants,
            stock=dict(passed=stock['passed'],total=stock['total'],gains=stock['gains'],losses=stock['losses'],
                groups={k:{f:r[f] for f in ('digest','gains','losses','resource_changes','wire_losses')}
                for k,r in stock['groups'].items()}),
            entry={k:x for k,x in entry.items() if k!='rows'},cross={k:x for k,x in cross.items() if k!='rows'},
            entry_digest=digest(entry['rows']),cross_digest=digest(cross['rows']),
            events={k:x for k,x in ev.items() if k!='rows'},events_digest=digest(ev['rows']))
        if name in ('v4',final):
            cart=invoke(OLD/'cart/check_cart.py',recordings,path)['arms']
            assert cart['integrated']['sha256']==pin
            assert cart['integrated']['changes']==cart['EP']['changes']
            search=invoke(P/'search/probe.py',path)['arms']['candidate']
            assert search['sha256']==pin
            out['cart']=dict(fields=cart['integrated']['tested'],changes=digest(cart['integrated']['changes']))
            out['choice']=invoke(OLD/'joint.py','choice',path)
            out['search']={k:x for k,x in search.items() if k!='sha256'}
        return out
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=dict(zip(names,pool.map(evaluate,names),strict=True))
    for name in ('v4',final):
        rows[name]['builder']=joint.check_source(paths[name].read_text())
        rows[name]['crossed']=joint.crossed(paths[name],False)
    return rows


if __name__=='__main__':
    assert __debug__
    if sys.argv[1] in ('--prior','--approval'):
        print(json.dumps((prior if sys.argv[1]=='--prior' else approval)(Path(sys.argv[2]))))
    else:
        v.e.TMP.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp:
            data=group(tmp,sys.argv[3:],Path(sys.argv[1]),sys.argv[2])
            print(json.dumps(data,indent=2,sort_keys=True))
