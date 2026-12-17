"""Generate v11 experiments only in the offline lab from the verified v10 commit."""
from functools import cache
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE = '6e4fc2548f4095ff107a035f5d1877945f4f3066'
PIN = 'f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5'
LAB = Path('/tmp/oro-f4-v1/v11-plan')


@cache
def base():
    raw = c.git(BASE,'agent.py')
    assert __debug__ and raw == c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode()) == dict(sha256=PIN,bytes=838145,usable=61854)
    return raw.decode()


def once(text, old, new):
    assert text.count(old)==1, old
    return text.replace(old,new)


def variant(arm):
    text = base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('AECDPLITXRVHBUSG') and len(arm)==len(set(arm))
    roles=set(arm)&set('LITXRV')
    stock=set(arm)&set('HBUSG')
    assert len(roles)<=1 and len(stock)<=1
    if 'P' in arm:
        text=runpy.run_path(str(HERE/'independent/capture11.py'))['apply'](text)
    if roles:
        test={'L':'local','I':'immediate','T':'declared','X':'echo','R':'literal','V':'prior'}[roles.pop()]
        text=runpy.run_path(str(HERE/'receipt/receipt11.py'))['apply'](text,test)
    flags=''.join(k for k in 'AECD' if k in arm)
    if flags:
        text=runpy.run_path(str(HERE/'approval/approval11.py'))['apply'](text,flags)
    if stock:
        text=runpy.run_path(str(HERE/'inventory11.py'))['apply'](text,stock.pop())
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
