"""Disposable v31 stock authority alternatives. No file writes."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
FROZEN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
ANCHOR="            if self.cancelled_order and order_turn and len(self.items)==1 and self.items[0].qty==1 and re.fullmatch("
STOP=r"""            if order_turn and ('stock',1) in self.order_events and len(self.items)==1 and self.items[0].qty==1 and re.fullmatch(
                    r"(?:please )?(?:do not|don['’]t) (?:change|edit|modify) (?:the|my) (?:cart|basket)(?:\. |,? and )(?:do not|don['’]t) (?:pay|check out|place the order)",instruction) and re.fullmatch(
                    r'(?:please )?(?:buy|order) (?:one|an?|1) (?:[\w-]+ ){0,2}'+re.escape(self.items[0].name.lower())+r'(?:\. (?:choose|pick) the cheapest(?: that fits)?)?',
                    ' '.join(self.request.lower().split()).rstrip('.!')):
                self.mandate='stop'
"""


def source():
    def committed(path):
        return subprocess.check_output(["git","show","238619bab:forks/fork_2/"+path],cwd=FORK)
    raw=committed("agent.py")
    assert raw==committed("dist/agent.py") and len(raw)==897625 and sha256(raw).hexdigest()==PIN
    frozen=committed("agent_v30.py")
    assert frozen==(FORK/"agent_v30.py").read_bytes() and len(frozen)==896335 and sha256(frozen).hexdigest()==FROZEN
    return raw.decode()


def insert(text,block):
    assert text.count(ANCHOR)==1 and block not in text
    return text.replace(ANCHOR,block+ANCHOR)


def trial(text):
    return insert(text,STOP)


def payment_only(text):
    return insert(text,STOP.replace("self.mandate='stop'","self.mandate='hold'"))


def broad(text):
    return insert(text,"            if ('stock',1) in self.order_events and 'do not pay' in instruction:self.mandate='stop'\n")


if __name__=="__main__":
    assert __debug__
    src=source()
    bodies=dict(base=src,trial=trial(src),payment=payment_only(src),broad=broad(src))
    for value in bodies.values():
        assert len(value.encode())<900000
        compile(value,"<disposable>","exec")
    print(json.dumps({k:dict(bytes=len(v.encode()),sha256=sha256(v.encode()).hexdigest()) for k,v in bodies.items()},indent=1))
