"""Explain the peer-table delta by changing only two static inputs in memory."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import FILES, HERE, PLANNED, v
sys.path.insert(0,str(HERE.parent/'v1-build'))
import originality as scan


def run():
    raw=builder.actual(FILES['source']).encode()
    origin=(v.c.FORK/'agent_v0.py').read_bytes()
    assert scan.digest(origin)==scan.BASELINE
    names=('forks/fork_2/agent.py','forks/fork_2/dist/agent.py')
    old={key:subprocess.check_output(['git','show',PLANNED+':'+key],cwd=v.c.ROOT) for key in names}
    peers=list(scan.team_sources())
    assert set(old)<=dict(peers).keys()
    results={}
    for mode,snapshot in [('build',{}),('plan',old)]:
        def sources():
            for name,data in peers:
                yield name,snapshot.get(name,data)
        with patch.object(scan,'team_sources',sources):
            table=scan.compare_peers(raw,origin,2,v.LAB.parent/'v6-peer')
        rows=table.pop('peers')
        table['peer_table_sha256']=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
        expected=(HERE/'out/originality-source.json' if mode=='build' else
                  v.HERE/'out/originality-DKATVRHL.json')
        assert table==v.c.read(expected)['team']
        results[mode]=dict(team=table, substituted=len(snapshot),
                           peer_inputs={key:scan.digest(snapshot.get(key,dict(peers)[key])) for key in names})
    return results


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
