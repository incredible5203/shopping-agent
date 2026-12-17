"""Read-only shop and model prefix replay. Abort on the first mismatch."""
import copy
from collections import Counter
import json
import os
from pathlib import Path
import sys
import threading
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[2]
ROOT = FORK.parents[1]
sys.path[:0] = [str(HERE), str(FORK/'analysis/v1-build'),str(ROOT/'tests'),str(ROOT/'forks/fork_1')]
import r20_replica_world as replica
from replica_basket import ReplicaBasket
from offline import load
import trial

PIN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'


class Stop(BaseException):
    pass


class Inline:
    """Keep the request boundary on the caller's stack. No replay past a stop."""
    def __init__(self, *, target, args, daemon):
        self.target, self.args = target, args

    def start(self):
        self.target(*self.args)


class Clock:
    def __init__(self):
        self.now = 1000.
    def monotonic(self):
        return self.now
    def sleep(self,delay):
        self.now += max(0,delay)
    time = monotonic
    perf_counter = monotonic


def read(path):
    return json.loads(path.read_bytes())


class Tape:
    def __init__(self, record, receipts):
        self.record = record
        parts = record['task'].split('+')
        self.store = (ReplicaBasket(parts, variants=record['variants']) if len(parts)>1 else
                      replica.ReplicaWorld(parts[0],variants=record['variants']))
        self.receipts = receipts
        self.n = 0
        self.stop = None
        self.lock = threading.Lock()
        self.cost = 0.

    def abort(self,reason):
        if not self.stop:
            self.stop = reason
        raise Stop

    def post_verbose(self,path,body):
        with self.lock:
            if self.stop:
                raise Stop
            if path == '/environment/call':
                if 'actions' in body and 'action' not in body:
                    return SimpleNamespace(data=None,error={'kind':'upstream','status':422,
                        'body':'{"error": "invalid_request", "detail": "one action per call"}'})
                k = len(self.store.calls)
                if k>=len(self.record['calls']) or body['action']!=self.record['calls'][k] or body['step']!=k+1:
                    self.abort('shop')
                data = self.store.respond(copy.deepcopy(body))
                if self.store.canonical_observations[-1]!=self.record['canonical_observations'][k]:
                    self.abort('observation')
            else:
                if path!='/inference/chat/completions':
                    self.abort('unknown')
                if self.n>=len(self.receipts):
                    self.abort('model_end')
                item = self.receipts[self.n]
                if body!=item['request']:
                    self.abort('model')
                assert item['status']==200
                data = copy.deepcopy(item['response'])
                self.cost += item['cost']
                self.n += 1
            return SimpleNamespace(data=data,error=None)


def run(a,record,receipts):
    tape = Tape(record,receipts)
    a.threading = SimpleNamespace(Thread=Inline, Lock=threading.Lock, Semaphore=threading.Semaphore,
                                  Event=threading.Event)
    a._llm = a._env = tape
    a.ProxyClient = lambda **kwargs: tape
    a._llm_short.clear()
    a.time = Clock()
    a._PACE.at=0
    trace=[]
    try:
        trace=a.agent_main(tape.store.episode())
    except Stop:
        pass
    return dict(stop=tape.stop,actions=len(tape.store.calls),models=tape.n,usd=round(tape.cost,9),
        terminal='order' if tape.store.orders else 'decline' if tape.store.declines else None,
        kinds=Counter(r['kind'] for r in trace if r['kind'] in {'blocked','crash','soft_crash','hr_notice_again','forced_refuse'}))


def panel(base, candidate):
    assert __debug__ and read(base/'manifest.json')['paid'] and read(base/'manifest.json')['seed']==0
    os.environ['REPLICA_SHOPPER_SEED']='0'
    agents = [load(FORK/'agent_v2.py'), load(candidate)]
    assert agents[0].source_digest==PIN and agents[1].source_digest!=PIN
    rows = []
    audit = {(e['cell'],e['task']):e for e in map(json.loads,(FORK/'analysis/v2-eval/episodes.jsonl').read_text().splitlines()) if e['version']=='v2'}
    for d in sorted(base.glob('*-v2-s0')):
        plan=read(d/'plan.json')
        cell=d.name[:-6]
        assert not plan['dry'] and plan['artifacts']['X0'][1]==PIN
        receipts={}
        with (d/'calls.jsonl').open() as stream:
            for r in map(json.loads,stream):
                receipts.setdefault(r['episode'],[]).append(r)
        for slot,task in plan['jobs']:
            row=audit[cell,task]
            w=read(d/'worlds'/f'{slot}-{task}.json')
            calls=receipts[slot+':'+task]
            assert len(calls)==row['calls'] and len(w['calls'])==row['actions']
            before,after=[run(a,w,calls) for a in agents]
            rows.append(dict(cell=cell,task=task,ground=row['checkout'].get('ground'),
                logged=dict(actions=len(w['calls']),models=len(calls),terminal=row['ending'],
                    original_credit=row['correct'],stock_conflict=row['sold_out_purchased']),
                control=before,trial=after))
    assert len(rows)==len(audit)==74
    return dict(pins=[a.source_digest for a in agents],
        exact={arm:sum(not r[arm]['stop'] and r[arm]['terminal'] is not None
            and r[arm]['actions']==r['logged']['actions'] and r[arm]['models']==r['logged']['models'] for r in rows)
            for arm in ('control','trial')},
        changed=sum(r['control']!=r['trial'] for r in rows),rows=rows)


if __name__ == '__main__':
    import tempfile
    if len(sys.argv)==3:
        print(json.dumps(panel(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,sort_keys=True))
    else:
        tmp=Path('/tmp/oro-f4-v1')
        tmp.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=tmp) as name:
            path=Path(name)/'candidate.py'
            path.write_text(trial.scoped((FORK/'agent_v2.py').read_text()))
            print(json.dumps(panel(Path(sys.argv[1]),path),indent=2,sort_keys=True))
