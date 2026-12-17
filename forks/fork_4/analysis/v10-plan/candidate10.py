"""Generate disposable v10 experiments from the committed v9 build."""
from functools import cache
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v8-plan'))
import capacity as c
BASE = '714f539328e71a21d9bf8971416c6ecd61a5f343'
PIN = 'e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f'
LAB = Path('/tmp/oro-f4-v1/v10-plan')


@cache
def base():
    raw = c.git(BASE, 'agent.py')
    assert __debug__ and raw == c.git(BASE, 'dist/agent.py')
    assert c.info(raw.decode()) == dict(sha256=PIN, bytes=837091, usable=62908)
    return raw.decode()


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def variant(arm):
    text = base()
    if arm == 'base':
        return text
    assert arm and set(arm) <= set('MVKJNYARTSF') and len(set(arm) & set('MVKJ')) <= 1 and len(set(arm) & set('RTSF')) <= 1
    if 'J' in arm:
        mark = "      if getattr(self,'pending_lines',None) is not None:"
        text = once(text, mark, """      if name==buy and order and data and not data.get('finished') and 'step' not in data:
        self.hold_exit=True
""" + mark)
    if set(arm) & set('MVK'):
        text = once(text, "and set(data)=={'step','observation','finished'})\n          and self.stale_checkout",
                    "and set(data) in ({'step','observation','finished'},{'observation','finished'}))\n          and self.stale_checkout")
        test = "if type(data['step']) is not int or data['step']!=self.retry_at:self.hold_exit=True"
        replace = "if type(data.get('step')) is not int or data['step']!=self.retry_at:self.hold_exit=True"
        if set(arm) & set('VK'):
            replace = "if 'step' in data and (type(data['step']) is not int or data['step']!=self.retry_at):self.hold_exit=True"
        text = once(text, test, replace)
    if 'K' in arm:
        text = once(text, "and self.stale_checkout(data['observation'])):",
                    "and self.stale_checkout(data['observation'])\n          and ('step' in data or data['observation'].get('pending') is True or data['observation'].get('ok') is False)):")
    if 'N' in arm:
        old = r"pending|processing|progress|review|awaiting|waiting)\b',_dump(data['observation'])"
        new = r"pending|processing|progress|review|awaiting|waiting|retry|resubmit|pay again|charge again|try again|submit a second payment)\b',_dump(data['observation'])"
        text = once(text, old, new)
    if 'Y' in arm:
        text = once(text, 'price and price[2].upper()==self.money and float(price[1])>self.payable)',
                    'price and (price[2].upper()!=self.money or float(price[1])>self.payable))')
    if 'F' in arm:
        text = runpy.run_path(str(HERE/'receipt/receipt10.py'))['apply'](text,'strict')
    if 'S' in arm:
        text = runpy.run_path(str(HERE/'receipt/receipt10.py'))['apply'](text,'shared')
    if 'T' in arm:
        text = runpy.run_path(str(HERE/'receipt/receipt10.py'))['apply'](text,'scoped')
    for key, file in [('R','receipt/receipt10.py'), ('A','approval/approval10.py')]:
        if key in arm:
            text = runpy.run_path(str(HERE/file))['apply'](text)
    return text


def write(arm, folder=LAB):
    folder.mkdir(parents=True, exist_ok=True)
    file = folder/(arm+'.py')
    text = variant(arm)
    assert c.info(text)['usable'] >= 0
    compile(text,'agent.py','exec')
    if not file.exists() or file.read_bytes()!=text.encode():
        file.write_bytes(text.encode())
    return file


if __name__ == '__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]}, sort_keys=True, indent=2))
