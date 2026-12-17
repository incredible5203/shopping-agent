"""Generate v12 experiments only in the offline lab from the verified v11 commit."""
from functools import cache
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE = 'd856dd0fc47d6098dc30b714d0032fd3d8abdbdc'
PIN = 'd53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4'
LAB = Path('/tmp/oro-f4-v1/v12-plan')


@cache
def base():
    raw = c.git(BASE,'agent.py')
    assert __debug__ and raw == c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode()) == dict(sha256=PIN,bytes=841425,usable=58574)
    return raw.decode()


def variant(arm):
    text = base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('PDTMHSUBR') and len(arm)==len(set(arm))
    flags=''.join(k for k in 'PD' if k in arm)
    if flags:
        text=runpy.run_path(str(HERE/'approval/clock12.py'))['apply'](text,flags)
    terms=set(arm)&set('TMH')
    assert len(terms)<=1
    if terms:
        mode={'T':'exact','M':'matched','H':'current'}[terms.pop()]
        text=runpy.run_path(str(HERE/'independent/terms12.py'))['apply'](text,mode)
    assert not ('S' in arm and 'U' in arm)
    flags=''.join(k for k in 'SUBR' if k in arm).replace('R','W')
    if flags:
        text=runpy.run_path(str(HERE/'receipt/exit12.py'))['apply'](text,flags)
    return text


def write(arm,folder=LAB):
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(arm+'.py')
    text=variant(arm)
    assert c.info(text)['usable']>=0
    compile(text,'agent.py','exec')
    if not file.exists() or file.read_bytes()!=text.encode():
        file.write_bytes(text.encode())
    return file


if __name__=='__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
