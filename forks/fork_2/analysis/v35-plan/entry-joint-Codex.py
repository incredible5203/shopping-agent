"""Remove either restricted component, then compare the nominated combined source with the same shops."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/'entry-scope-Codex.py'))
A=S['A']
V=runpy.run_path(str(HERE/'entry-verify-Codex.py'))


def panel(job):
    return S["run"](job)


def run(control,integrated):
    V['verify']()
    old,pressure,study=map(V['load'],('store','pressure','scope'))
    selected=study['arms']['pending']
    choice=S['candidate'](control)['pending']
    assert sha256(choice.encode()).hexdigest()==selected['sha256']
    guard=A['CHECK']
    assert choice.count(guard)==1
    reader_only=choice.replace(guard,'')
    room=S['P']['CAP']['compact'](control.read_text(),5)
    check_only=A['apply'](room,reader=False)
    assert A['apply'](reader_only,reader=False)==choice
    assert sha256(check_only.encode()).hexdigest()==old['arms']['guard']['sha256']
    with TemporaryDirectory() as work:
        paths=dict(reader=Path(work)/'reader.py',guard=Path(work)/'guard.py',combined=integrated)
        paths['reader'].write_text(reader_only)
        paths['guard'].write_text(check_only)
        with ProcessPoolExecutor(max_workers=3) as pool:
            tested=dict(pool.map(panel,paths.items()))
    out=dict(arms={},records={})
    for key,trial in tested.items():
        dest=out['arms'][key]=dict(bytes=trial['bytes'],sha256=trial['sha256'])
        for group,rows in trial['data'].items():
            def restore(tag):
                data=pressure if group=='pressure' else old
                arm=data['arms'][tag]
                refs=(arm if group=='pressure' else arm[group])['refs']
                return {k:data['records'][r] for k,r in refs.items()}
            base=restore('base')
            expected=restore('both')
            expected.update({k:study['records'][r] for k,r in selected[group]['changes_against_both'].items()})
            numbers=S['S']['summarize'](base,rows)
            changed={}
            for name,value in rows.items():
                if value==expected[name]:
                    continue
                pin=sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:20]
                assert out['records'].setdefault(pin,value)==value
                changed[name]=pin
            dest[group]=dict(**numbers,changes_against_pending=changed)
    return out


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    result=run(*map(Path,sys.argv[1:]))
    print(json.dumps(result,indent=1))
    for group in V['SHOPS']:
        assert not result['arms']['guard'][group]['changed']
        assert not result['arms']['reader'][group]['protected']
        assert not result['arms']['combined'][group]['protected']
        assert not result['arms']['combined'][group]['changes_against_pending']
    assert tuple(result['arms']['reader'][group]['correct'] for group in V['SHOPS'])==(39,31,60,18)
    assert tuple(result['arms']['combined'][group]['correct'] for group in V['SHOPS'])==V['GOAL']
