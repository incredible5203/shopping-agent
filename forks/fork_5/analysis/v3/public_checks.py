"""Reproduce the public proxy and cached observation checks using local inputs."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise3
from exercise3 import d
import client

def receipts(a):
    q=d.p.initial(a)
    q.process=[dict(step=d.END,messages=1,when='end',reply=False)]
    q.cart_at=q.step-1
    q.done_log=['synthetic']
    before=q.gate_key('end')
    groups={key:Counter() for key in ('all','pass','loss')}
    for row,data in d.records():
        for turn in data['interaction']:
            text=turn.get('shopper_message')
            if text is None:
                continue
            assert len(turn['calls'])==1
            seen=turn['calls'][0]['observation']
            q.receipts.clear()
            q.keep_receipt(before,'contact',{},seen,'I am declining this order.')
            accepted=bool(q.receipts.get(1) and d.END in q.receipts[1][1])
            for key in ('all','pass' if row['result']=='passed' else 'loss'):
                groups[key].update(messages=1,matches_spoken_field=int(q.contact_words(seen)==text),
                                   notice_shape_accepted=int(accepted))
    planned=d.read('shapes.json')
    assert all(dict(v)==planned[d.FINAL+'/'+k] for k,v in groups.items())
    return groups

def verify(src):
    with patch.object(client.exercise,'load',exercise3.load):
        proxy=client.probe(src)
    assert proxy==dict(d.read('../v2/client.json'),candidate=d.sha(src.read_bytes()))
    a=exercise3.load(src)
    controls=d.e.normalized(d.e.observations.probe(a))
    assert controls==d.read('../v1/observations.json') and not controls['unmatched_shapes']
    return dict(client=proxy,cart=controls['totals'],archive=d.sha(d.encode(controls).encode()),messages=receipts(a))

if __name__=='__main__':
    assert __debug__
    src=d.FORK/('agent_v3.py' if '--frozen' in sys.argv else 'agent.py')
    print(d.encode(verify(src)),end='')
