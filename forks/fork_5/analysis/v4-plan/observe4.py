"""Read-only pins, whole-program dependencies and retrospective action indicators."""
import json, sys, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v3-plan'),str(HERE.parent/'v3')]
import observe3 as o
from observe3 import FORK,ROOT,encode,sha
H=o.history
BUILD='a1212fe6986d64edcad2985b17145cd68c1b0b07'
FREEZE='5ce3c1e53a5b97e2c1e3e73225072c4c22371377'
SHA='e1879c8584caa3252d60d4ad1203a82032ed2cb5ecdbadc7970f52684ea45972'
SOURCE=(FORK/'agent_v3.py').read_bytes()

def read(name):
    return json.loads((HERE/name).read_bytes())

def pin():
    assert len(SOURCE)==805703 and sha(SOURCE)==SHA
    record=read('../../agent_v3.json')
    assert record['build_commit']==BUILD and record['artifact']['sha256']==SHA and record['gates']['ok']
    for name in ('agent_v3.py','agent.py','dist/agent.py','agent_v3.json','analysis/v3/checks.json','analysis/v3/raw.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and (name.endswith('.json') or data==SOURCE)
        rev=FREEZE if name.startswith('agent_v3') else BUILD
        assert subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==data
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA)

def dependencies():
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):
        return o.dependencies()

def archive():
    prior={r['episode']:r for r in o.read('archive.json')['episodes']}
    rows={}
    groups=defaultdict(Counter)
    shapes=Counter()
    for rec,body in o.records():
        row=prior[rec['episode']]
        turns=body['interaction']
        calls=[(t.get('shopper_message') is not None,c) for t in turns for c in t['calls']]
        end=calls[-1][1]
        writes=[i for i,(_,c) in enumerate(calls) if c['tool_name'] in H.EDIT]
        attempts=[i for i,(_,c) in enumerate(calls[:-1]) if c['tool_name']==end['tool_name'] and c['args']==end['args']]
        for i in attempts:
            seen=calls[i][1]['observation']
            shapes[','.join(sorted(seen)) if type(seen)==dict else type(seen).__name__]+=1
        after=calls[writes[-1]+1:-1] if writes else []
        ids=H.sku(calls[writes[-1]][1]['args']) if writes else set()
        keyed=[c for talk,c in after if not talk and H.sku(c['args']) & ids and c['tool_name']!=end['tool_name']]
        sides=[c for talk,c in calls if talk and isinstance(c['observation'],dict) and
               any(isinstance(v,list) and v for v in c['observation'].values())]
        values=dict(episodes=1,shared=row['shared'],write=bool(writes),last_write_one_id=len(ids)==1,
                    keyed_after_write=bool(keyed),talk_after_write=any(t for t,c in after),
                    write_directly_before_end=bool(writes and not after),same_terminal_before=bool(attempts),
                    additional_list=bool(sides),split=row['split'],other_pass=row['other_pass'])
        rows[rec['episode']]=dict(values,race=row['race'],task=row['task'],family=row['family'],
                                  outcome=row['result'],terminal=row['disposition'])
        for key in ('all',row['disposition'],row['result'],row['disposition']+'/'+row['result'],row['family']):
            groups[key].update(values)
    assert len(rows)==720
    return dict(groups=dict(groups),repeated_response_shapes=dict(shapes),rows=rows)

if __name__=='__main__':
    assert __debug__
    pin()
    print(encode(archive() if '--raw' in sys.argv else dependencies()),end='')
