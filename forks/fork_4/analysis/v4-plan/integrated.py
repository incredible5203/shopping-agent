"""Cross the changes on pinned sources. Every shop and all scripted responses stay local."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate as e
import joint

HERE=e.HERE
PREV=e.PREV


def call(script,*args):
    return json.loads(subprocess.check_output([sys.executable,'-IB',str(script),*map(str,args)]))


def run(tmp,recordings):
    names=('v3','VRA','VTG','WUG','MG','WKG','DJ')
    files={arm:e.write(tmp,arm) for arm in names}
    events=call(HERE/'approval/events.py',*files.values())
    controls={n:events[str(p)] for n,p in files.items()}
    for n,r in controls.items():
        assert r['sha256']==sha256(files[n].read_bytes()).hexdigest()
    stock=json.loads((HERE/'stock/results.json').read_bytes())
    searches=json.loads((HERE/'search/results.json').read_bytes())
    def evaluate(n):
        path=files[n]
        core=call(HERE/'approval/probe.py',path)
        probe=call(HERE/'stock/probe.py',path)
        assert probe['v3']==stock['v3']
        trial=probe['arms']['candidate']
        assert trial['sha256']==controls[n]['sha256']==core['sha256']
        result=dict(sha256=core['sha256'],approval=core,stock=trial['groups'])
        if n in ('WKG','MG','DJ'):
            result['choice']=call(PREV/'joint.py','choice',path)
            cart=call(PREV/'cart/check_cart.py',recordings,path)
            assert cart['arms']['integrated']['sha256']==result['sha256']
            assert cart['arms']['EP']['changes']==cart['arms']['integrated']['changes']
            result['cart']=dict(digest=e.digest(cart),fields=cart['arms']['integrated']['tested'])
            search=call(HERE/'search/probe.py',path)
            assert search['v3']==searches['v3'] and not search['arms']['candidate']['changed']
            result['search']=search['arms']['candidate']
        return result
    with ThreadPoolExecutor(max_workers=3) as pool:
        data=dict(zip(names,pool.map(evaluate,names),strict=True))
    for n in ('MG','WKG','DJ'):
        data[n]['builder']=joint.check_source(files[n].read_text())
        data[n]['crossed']=joint.crossed(files[n],n=='WKG')
        assert not controls[n]['losses']
        for k,r in data[n]['stock'].items():
            assert not r['losses'] and not r['prior_pass_changes'] and not r['resource_changes'],(n,k)
    for n in ('VRA','VTG','WUG'):
        assert data[n]['stock']==stock['arms']['R']['groups']
    assert data['DJ']['stock']==data['MG']['stock']==stock['arms']['v3']['groups']
    return dict(events=controls,comparison=data)


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        print(json.dumps(run(tmp,Path(sys.argv[1])),indent=2,sort_keys=True))
