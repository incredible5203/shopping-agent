"""Recheck both programs on the numbered base, including an alternate stopping policy."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import orders44 as sim,fields44 as state
from trial44 import *

def replay(a):
    s=sim.group(a)
    assert json.loads(json.dumps(s))==packed('orders.json.xz')[a]
    assert state.group(a)==packed('fields.json.xz')[a]
    assert sim.visits(a)==read('visits.json')[a]

def probe(a):
    # Diagnostic only. Assume a perfect detector at a known event and intervene
    # after delivery. This is an upper bound on recognition, never miner input.
    m=sim.store.load(a)
    old=m.Loom.note_seen
    out=[]
    for i,c in enumerate(sim.cases()):
        if c[0]!='words' or c[4] not in ('confirm','indirect','answer','limited','cancellation','second','choice'):continue
        for mode in ('unmodified','block question','hold','both'):
            def mark(o,d,n,args):
                old(o,d,n,args)
                if n!=o.roles.get('ask') or o.msg_used!=0:return
                if mode in ('block question','both'):o.closed_questions=True
                if mode in ('hold','both'):o.held_topic=True
            with patch.object(m.Loom,'note_seen',mark):
                item=sim.play(m,c)
            out.append(dict(id=i,mode=mode,record=item))
    return out

if __name__=='__main__':
    sim.t,sim.reader,sim.store=setup(Path(sys.argv[1]))
    with ProcessPoolExecutor(4) as pool:
        tests=[pool.submit(replay,a) for a in ('B','QLRS')]
        more=pool.submit(probe,'QLRS')
        for f in tests:f.result()
        write('probe.json.xz',more.result())
