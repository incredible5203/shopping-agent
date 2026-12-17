"""Execute a planned comparison using a specific file for the selected arm."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import revision as r
from revision import ARM, PLAN, LAB, v


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def comparison(op,path,folder,paid):
    api=runpy.run_path(str(PLAN/(op+'.py')))
    expected=v.read(PLAN/(op+'.json'))
    identity=v.info(path.read_text())
    if op=='prefixes':
        result=api['exercise'](ARM,str(folder),paid)
        expected.update(identity)
        expected['history']['sha256']=identity['sha256']
    elif op=='limits':
        result=api['run'](folder)
        assert not result['needs_review'] and result['median_ms']<=20
        assert result['sha256']==identity['sha256'] and result['results']==expected['results']
        return result
    else:
        if op=='panels':
            keys=['v6',ARM]
            with patch.dict(api['run'].__globals__,ARMS=keys):
                result=api['run'](folder)
            expected={k:expected[k] for k in keys}
        elif op=='interactions':
            result=api['run'](['v6','TQ',ARM,ARM+'Q'])
        elif op=='matrix':
            result=api['matrix']([])
        else:
            assert op=='decisions'
            result=api['run']()
        for key,row in expected.items():
            prior=v.info(r.original(key))
            current=v.info(v.trial(key))
            for k,value in prior.items():
                if k in row:
                    assert row[k]==value
                    row[k]=current[k]
    assert result==expected,(op,[k for k in result if result[k]!=expected[k]])
    record=dict(equal_except_verified_file_identity=True,comparison_digest=digest(result))
    if op=='panels':
        record.update(result[ARM],baseline=result['v6']['totals'])
    elif op=='prefixes':
        record.update(result)
    else:
        record['variants']=len(result)
        record['selected']=result[ARM] if op!='decisions' else dict(
            gained=result[ARM]['gained'],requests=result[ARM]['requests'])
    return record


def run(label,op,paid):
    assert __debug__
    lab=LAB/label
    lab.mkdir(parents=True,exist_ok=True)
    file={'source':r.FILES[0],'distribution':r.FILES[1],'trial':LAB/'CEH.py'}[label]
    raw=file.read_bytes()
    assert len(raw)<900000 and raw.decode('utf-8')==r.revised()
    uses=[]
    write=v.write
    def dispatch(arm,folder=v.TMP):
        if arm==ARM:
            uses.append(arm)
            return file
        return write(arm,folder)
    # Repeat every development arm. Only the selected treatment is read from the build.
    # Disposable siblings with the new contract use the same guards, including Q and G.
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder, patch.object(v,'trial',r.revised), patch.object(v,'write',dispatch):
        result=comparison(op,file,Path(folder),paid)
    assert uses==[ARM] and file.read_bytes()==raw
    record=dict(file=label,sha256=sha256(raw).hexdigest(),test=op,result=result)
    (lab/(op+'.json')).write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(label,op,record['sha256'],'pass')


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
