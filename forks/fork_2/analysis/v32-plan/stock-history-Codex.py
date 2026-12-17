"""Offline v29 replay on v31 and one isolated authority proposal."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'stock-Codex.py'))
L=HERE.parent/'v31-plan'
H=runpy.run_path(str(L/'recovery-history-Codex.py'))
PRIOR=json.loads((L/'recovery-history-Codex.json').read_text())
WATCH={(r['cell'],r['task']):r for r in PRIOR['rows']}


def replay(archive):
    src=S['source']()
    with TemporaryDirectory() as work:
        paths={}
        for arm,body in dict(base=src,trial=S['trial'](src)).items():
            paths[arm]=Path(work)/(arm+'.py')
            paths[arm].write_text(body)
        results=[]
        for cell in sorted({k[0] for k in WATCH}):
            for _,episode,disk,calls in H['R']['records']('v29',archive,cell):
                key=cell,episode['task']
                if key not in WATCH:continue
                h=H['G']['REPLAY'][key]
                clock=h['clock']=='provider estimate'
                calls.sort(key=lambda c:c['call'])
                baseline,conflicts,pools,decisions=H['measure'](paths['base'],episode,disk,calls,clock)
                states=baseline.pop('states')
                assert baseline=={k:v for k,v in h['v29'].items() if k!='observed'}
                original=WATCH[key]
                for k,v in dict(conflicts=conflicts,pools=pools,decisions=decisions).items():
                    assert json.loads(json.dumps(v))==original[k],(key,k)
                row=H['I']['trace'](paths['trial'],episode,disk,calls,clock,states)
                row.pop('states',None)
                if row['exact']:assert row==baseline
                results.append(dict(cell=cell,task=key[1],event=original['event'],credit=original['credit'],
                         calls=len(calls),buckets=[r['result'] for r in decisions if r['result']!='clear'],
                         **{k:row.get(k) for k in ('exact','reason','matched','prefix')}))
        assert len(results)==len(WATCH)==16
        assert sum(len(r['buckets']) for r in results)==36
        return dict(pins={k:sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},rows=results)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(replay(Path(sys.argv[1])),indent=1))
