"""Build only disposable offline variants from the pinned working source."""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
P = HERE.parent/'v4-plan'
Z = HERE.parent/'v4-build'
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
sys.path.insert(0,str(P))
import evaluate as e

BUILD = 'be67e48d5ebd6a37720133b72833c694686e512b'
SOURCE = '5110ee7726b8507fd7b666ace9a4db7b31445eef'
PIN = '07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f'
skip = tuple(x[0] for x in e.space.SPECS[:6])+e.OMIT
digest = e.digest
read = lambda path:json.loads(Path(path).read_bytes())
EXTRA=[('pair_tool',"self.roles.get('compare')"),('buy_tool',"self.roles.get('buy')"),
       ('ask_tool',"self.roles.get('ask')")]
EXTRA += [
    ('_line',"self.items[number - 1]",'self, number'),
    ('_ids',"[i for i, _ in self.records_in(seen)]",'self, seen'),
    ('_buy_args',"_checkout_fields(self.brief, self.schemas, buy, faults)",'self, buy, faults'),
    ('recent_view',"self.cart_view is not None and self.cart_seen_at >= self.cart_at"),
    ('priced_cap',"_fits_kind(self.budget, 'number')"),
]
e.space.SPECS.extend(EXTRA)
DEPTH = {'D':19,'E':20,'F':21,'H':22,'L':27}
ARMS = ('v4','D','S','A','SA','DS','DA','DSA')


@cache
def control():
    e.old.check_pins()
    for commit, rel in ((SOURCE,'agent.py'),(BUILD,'agent.py'),(BUILD,'dist/agent.py')):
        raw = subprocess.check_output(['git','show',commit+':'+str((FORK/rel).relative_to(ROOT))],cwd=ROOT)
        assert len(raw) == 899994 and sha256(raw).hexdigest() == PIN
    return raw.decode()


@cache
def trial(arm):
    if arm == 'v4':
        return control()
    if arm[0] in DEPTH:
        return e.space.factor(trial(arm[1:] or 'v4'),DEPTH[arm[0]],skip)[0]
    if arm[-1]=='V':
        return runpy.run_path(str(HERE/'notice.py'))['confirmed'](trial(arm[:-1] or 'v4'))
    if arm[0]=='W':
        return runpy.run_path(str(HERE/'persistence.py'))['wire'](trial(arm[1:] or 'v4'))
    if arm[-1]=='U':
        return runpy.run_path(str(HERE/'notice.py'))['once'](trial(arm[:-1] or 'v4'))
    if arm[-1] in 'TXY':
        return runpy.run_path(str(HERE/'notice.py'))['apply'](trial(arm[:-1] or 'v4'),{'T':'bounded','X':'loose','Y':'early'}[arm[-1]])
    assert arm in ('S','A','SA','G','SG','R','RG','N','NG','B','BG')
    src=control()
    for letter,folder in (('S','stock'),('A','approval')):
        if letter in arm:
            src=runpy.run_path(str(HERE/folder/'trial.py'))['change'](src)
    if 'G' in arm:
        src=runpy.run_path(str(HERE/'approval/trial.py'))['guarded'](src)
    if arm[0] in 'RNB':
        src=runpy.run_path(str(HERE/'persistence.py'))['extend'](src,{'R':'read','N':'named','B':'context'}[arm[0]])
    return src


def write(folder, arm):
    path=Path(folder)/(arm+'.py')
    path.write_text(trial(arm))
    return path


if __name__ == '__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for name in sys.argv[2:] or ARMS:
        raw=write(folder,name).read_bytes()
        print(name,len(raw),sha256(raw).hexdigest())
