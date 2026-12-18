"""Compose disposable experiments from the immutable v13 pair. Never write a live path."""
from functools import cache
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='c1376095a243d3b2492145590bbf4e4775344099'
PIN='2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e'
LAB=Path('/tmp/oro-f4-v1/v14-plan')


@cache
def base():
    raw=c.git(BASE,'agent_v13.py')
    assert __debug__ and raw==c.git(BASE,'agent.py')==c.git(BASE,'dist/agent.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=849080,usable=50919)
    return raw.decode()


def expand(text):
    old="""and self.consent==self.order_key() and self.payment_recorded(data['observation'])):
          self.stale_order=self.cart_lines.copy()"""
    new="""and self.consent==self.order_key()):
          if self.payment_recorded(data['observation']):
            self.stale_order=self.cart_lines.copy()"""
    assert text.count(old)==1
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':
        return text
    assert arm and set(arm)<=set('HLDKABVTXR') and len(set(arm))==len(arm)
    if set(arm)&set('HDKBVTXR'):
        text=expand(text)
    for code,src in (('DKA','approval/approval14'),('BVTR','receipt/exit14'),('HLX','transfer/carry14')):
        flags=''.join(k for k in code if k in arm)
        if flags:
            text=runpy.run_path(str(HERE/(src+'.py')))['apply'](text,flags)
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
