"""Preserve an existing payment term across a fresh verified offer. Disposable transforms."""
from hashlib import sha256
from pathlib import Path
import json,subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
FROZEN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
SNAP="                prior_scope = self.mandate"
GUARD="not earlier and prior_scope in ('hold','stop') and self.mandate==''"
RESTORE="                    self.mandate = prior_scope"
ACTIVE="not earlier and self.mandate=='' and (prior_scope in ('hold','stop') or prior_scope=='' and prior_term and self.pay_term is None)"


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def snapshot(text):
    return once(text,SNAP,"                prior_scope,prior_term = self.mandate,getattr(self,'pay_term',None)")


def trial(text):
    code=once(snapshot(text),GUARD,ACTIVE)
    return once(code,RESTORE,RESTORE+"\n                    if prior_term and self.pay_term is None:self.pay_term = prior_term")


def broad(text):
    before="                need = key + ': ' + hits[0]"
    return once(snapshot(text),before,"                if not earlier and prior_term and self.pay_term is None:self.pay_term = prior_term\n"+before)


def sticky(text):
    return once(text,"if getattr(self,'pay_term',None) and channel!='brief':","if False and getattr(self,'pay_term',None) and channel!='brief':")


def source():
    def committed(path):
        return subprocess.check_output(["git","show","238619bab:forks/fork_2/"+path],cwd=FORK)
    raw=committed("agent.py")
    assert raw==committed("dist/agent.py") and len(raw)==897625 and sha256(raw).hexdigest()==PIN
    frozen=(FORK/"agent_v30.py").read_bytes()
    assert frozen==committed("agent_v30.py") and len(frozen)==896335 and sha256(frozen).hexdigest()==FROZEN
    return raw.decode("utf8")


def variants():
    text=source()
    bodies=dict(base=text,trial=trial(text),broad=broad(text),sticky=sticky(text))
    for value in bodies.values():
        assert len(value.encode())<900000
        compile(value,"<disposable>","exec")
    return bodies


if __name__=="__main__":
    assert __debug__
    print(json.dumps({k:dict(bytes=len(v.encode()),sha256=sha256(v.encode()).hexdigest()) for k,v in variants().items()},indent=1))
