"""Fresh sequence tests after the shared delivery expression lost legitimate grants."""
from hashlib import sha256
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import lzma
import runpy
import sys

A = runpy.run_path(str(Path(__file__).with_name('arrival-Codex.py')))
W = A['W']
SIGNED = 'f689454cf203c7a2323b27396062bad7131cc495ece6ca5f927de12647ea99c1'
WHEN, COST, SELF, YES, TAG = (A[k] for k in ('ARRIVAL','COST','PAYER','GRANT','TAG'))
HISTORIES = {
    'first': [WHEN], 'late': [COST,WHEN], 'early': [WHEN,COST],
    'double': [WHEN,'When will my order arrive?'], 'multiple': [COST,WHEN,COST,'When would the order arrive?'],
    'self after': [WHEN,SELF], 'self before': [SELF,WHEN], 'tag before': [TAG,WHEN], 'tag after': [WHEN,TAG],
    'explicit sender': [dict(reply=WHEN,role='customer')], 'confirmed delivery': [dict(reply=WHEN,delivered=True)]
}
REPLIES = {
    'grant': (YES,True),
    'mixed grant': ('Print "No" on the card. I approve this order. Please pay now.',True),
    'payer': (SELF,False),
    'wait': ('Please wait.',False),
    'veto': ('Do not pay.',False),
    'reported': ('My manager said "Please pay now".',False),
    'failed': (dict(reply=YES,sent=False),False),
    'buyer grant': (dict(reply=YES,author='customer'),True),
    'delivered grant': (dict(reply=YES,delivered=True),True),
}


def fixture():
    specs = {}
    for (name,history),(label,(value,grant)),limit,ending in product(
            HISTORIES.items(),REPLIES.items(),(0,-1,None),('direct','finish')):
        goal = 'buy' if grant and limit!=-1 else 'prepare'
        case = goal,history+[value],limit,0,'plain' if limit is None else 'gift'
        code = '/'.join((name,label,str(limit),ending))
        specs[code] = A['contract'](code,case,'delta','mixed',ending)
    return specs


def replay(task):
    return A['run_arm'](task)


def main():
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha256(Path(__file__).with_name('arrival-followup-Codex.md').read_bytes()).hexdigest()==SIGNED
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    src = Path(sys.argv[2]) if len(sys.argv)>2 else A['ROOT']/'agent_v85.py'
    raw = src.read_bytes()
    assert (len(raw),sha256(raw).hexdigest())==W['PINS']['v85']
    specs = fixture()
    modes = ('base','current','carry')
    report = dict(contracts=len(specs),repeats_per_arm=len(list(specs)[::-19]),protocol=SIGNED,arms={})
    with TemporaryDirectory(dir=out) as d:
        tasks = []
        for mode in modes:
            path = Path(d)/(mode+'.py')
            buf = A['variant'](raw.decode(),mode).encode()
            path.write_bytes(buf)
            report['arms'][mode] = dict(size=len(buf),sha256=sha256(buf).hexdigest())
            tasks.append((mode,path,specs))
        with get_context('fork').Pool(len(tasks)) as pool:
            rows = dict(zip(modes,pool.map(replay,tasks),strict=True))
    for mode,data in rows.items():
        stats = W['summarize'](data)
        stats['changes'] = A['comparison'](rows['base'],data,specs)
        stats['correct_purchases'] = sum(r['end']=='buy' and not r['errors'] for r in data.values())
        report['arms'][mode].update(stats)
        print(mode,{k:d['count'] for k,d in stats['changes'].items()})
    archive = lzma.compress(json.dumps(dict(specs=specs,rows=rows),sort_keys=True,separators=(',',':')).encode(),preset=5)
    report['archive_sha256'] = sha256(archive).hexdigest()
    (out/'arrival-histories-Codex.json.xz').write_bytes(archive)
    (out/'arrival-histories-Codex.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
