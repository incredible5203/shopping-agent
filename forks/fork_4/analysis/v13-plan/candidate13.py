"""Construct disposable v13 experiments from the frozen Git reference."""
from functools import cache
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='68f0d4c727a6e78f767322ee6e34f50215dde137'
PIN='6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01'
LAB=Path('/tmp/oro-f4-v1/v13-plan')


@cache
def base():
    raw=c.git(BASE,'agent_v12.py')
    assert __debug__ and raw==c.git(BASE,'agent.py')==c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=844626,usable=55373)
    return raw.decode()


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('CNQELGRVMKJDYTU') and len(set(arm))==len(arm)
    for code,src in (('CNQ','approval/receipt13'),('EL','independent/clock13'),
                     ('GRVM','receipt/exit13'),('KJDY','closing13')):
        flags=''.join(k for k in code if k in arm)
        if flags:
            text=runpy.run_path(str(HERE/(src+'.py')))['apply'](text,flags.replace('R','E'))
    if 'T' in arm or 'U' in arm:
        assert 'CNQ' in arm and not ('T' in arm and 'U' in arm)
        text=runpy.run_path(str(HERE/'delivery13.py'))['apply'](text,'U' if 'U' in arm else 'T')
    return text


def write(arm,folder=None):
    folder=LAB if folder is None else folder
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(arm+'.py')
    text=variant(arm)
    assert c.info(text)['usable']>=0
    compile(text,'agent.py','exec')
    if not file.exists() or file.read_bytes()!=text.encode():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:
            t.write(text.encode())
        Path(t.name).replace(file)
    return file


if __name__=='__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
