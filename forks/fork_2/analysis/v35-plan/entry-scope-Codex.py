"""Cross-check the optional-interview restriction and an excessive stop against both public shops."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'entry-store-Codex.py'))
A=S['A']
P=runpy.run_path(str(HERE/'entry-pressure-Codex.py'))
read=lambda p:json.loads(p.read_bytes())


def candidate(source):
    raw=source.read_bytes()
    assert len(raw)==899816 and sha256(raw).hexdigest()==A['PIN']
    frozen=HERE.parents[1]/'agent_v34.py'
    if frozen.exists():
        assert raw==frozen.read_bytes()
    room=P['CAP']['compact'](raw.decode(),5)
    rule=A['RULE']
    return dict(pending=A['pending'](room),
                all_stop=A['apply'](room).replace(rule,rule.replace("'stop' if m[1] or limit=='stop' else 'hold'","'stop'")))


def run(job):
    key, path=job
    _,data=S['panel'](job)
    data['data']['pressure']=P['panel'](job)[1]
    return key,data


def main(control,extra=None):
    standard=read(HERE/'entry-store-Codex.json')
    pressure=read(HERE/'entry-pressure-Codex.json')
    def panel(group,arm):
        src=pressure if group=='pressure' else standard
        refs=src['arms'][arm] if group=='pressure' else src['arms'][arm][group]
        return {k:src['records'][r] for k,r in refs['refs'].items()}
    output=dict(arms={},records={})
    with TemporaryDirectory() as work:
        paths={}
        for key,text in candidate(control).items():
            paths[key]=Path(work)/(key+'.py')
            paths[key].write_text(text)
        if extra:
            paths['combined']=extra
        with ProcessPoolExecutor(max_workers=2) as pool:
            results=dict(pool.map(run,paths.items()))
    for key,r in results.items():
        dest=output['arms'][key]=dict(bytes=r['bytes'],sha256=r['sha256'])
        for group,rows in r['data'].items():
            previous=panel(group,'both')
            baseline=panel(group,'base')
            summary=S['summarize'](baseline,rows)
            changes={}
            for name,row in rows.items():
                if row==previous[name]:
                    continue
                pin=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
                assert output['records'].setdefault(pin,row)==row
                changes[name]=pin
            dest[group]=dict(**summary,changes_against_both=changes)
    return output


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    result=main(*map(Path,sys.argv[1:]))
    print(json.dumps(result,indent=1))
