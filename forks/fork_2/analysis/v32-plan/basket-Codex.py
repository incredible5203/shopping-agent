"""Disposable tests of optional property scheduling. No episode or evaluator inputs."""
from hashlib import sha256
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
FROZEN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
ANCHOR="                number, labels = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)"
DIRECT=r"""re.search(r'(?:^|[.!?]\s+)(?:please\s+)?ask (?:me )?(?:only )?one (?:thing|question|detail) at a time\b',self.request,re.I)"""
FIRST="not self.msg_used and len(self.items)>self.msgs_free()"


def source():
    def committed(path):
        return subprocess.check_output(["git","show","238619bab:forks/fork_2/"+path],cwd=FORK)
    raw=committed("agent.py")
    assert raw==committed("dist/agent.py") and len(raw)==897625 and sha256(raw).hexdigest()==PIN
    frozen=(FORK/"agent_v30.py").read_bytes()
    assert frozen==committed("agent_v30.py") and len(frozen)==896335 and sha256(frozen).hexdigest()==FROZEN
    return raw.decode()


def limit(text,when):
    assert text.count(ANCHOR)==1
    return text.replace(ANCHOR,ANCHOR+"\n                if len(self.items)>1 and not self.process and "+when+": labels=labels[:1]")


def trial(text):
    return limit(text,DIRECT)


def variants():
    text=source()
    bodies=dict(base=text,trial=trial(text),first=limit(text,FIRST),broad=limit(text,"True"),
                combined=limit(text,"("+FIRST+" or "+DIRECT+")"))
    for value in bodies.values():
        assert len(value.encode())<900000
        compile(value,"<disposable>","exec")
    return bodies
