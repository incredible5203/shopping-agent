"""Finite entrypoint comparison; source-order ambiguity is retained as a limit."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from test_mixed_r8_remediation import episode, P

CONTROL='91307180f1887677429de67a94ae1bb53b814b59'


def main():
    rows=[];sources={};load=P.C.load
    with tempfile.TemporaryDirectory(prefix='oro-mixed-r10-boundary-') as tmp:
        for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
            source=ROOT/'implementations/mixed_adaptive'/filename
            old=subprocess.check_output(['git','show',CONTROL+':implementations/mixed_adaptive/'+filename],cwd=ROOT)
            path=Path(tmp)/filename;path.write_bytes(old)
            sources[name]={'current_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'control_sha256':hashlib.sha256(old).hexdigest(),'control_commit':CONTROL}
            for version,target in [('control',path),('current',source)]:
                for text,observed in [('Yes, green/white.',False),('Yes, green & white.',False),('Green, get that one.',False),('Green — buy that one.',False),('Blue, get that one.',True),('Fantastic — get that one for me.',False)]:
                    with pytest.MonkeyPatch.context() as monkeypatch:
                        monkeypatch.setattr(P.C,'load',lambda _path:load(target))
                        if observed:
                            init=P.CartWorld.__init__
                            def initialise(world,*args,**kwargs):
                                init(world,*args,**kwargs);world.rows['b']['attributes']['color']='blue'
                            monkeypatch.setattr(P.CartWorld,'__init__',initialise)
                        value=episode(filename,name,text,monkeypatch,complete=True)
                        row={'candidate':name,'version':version,'source':text,'contrary_value_observed':observed,'bought':value['bought'],'questions':value['questions'],'calls':value['calls']}
                        rows.append(row);print(json.dumps({key:row[key] for key in ('candidate','version','source','contrary_value_observed','bought')},ensure_ascii=False),flush=True)
    (HERE/'boundary-results.json').write_text(json.dumps({'sources':sources,'episodes':rows},indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':main()
