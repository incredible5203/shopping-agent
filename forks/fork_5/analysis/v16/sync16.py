"""Refresh concurrent peer updates without reusing any measurement across hashes."""
from collections import defaultdict
from pathlib import Path
import sys,json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build16 as b

def sync():
    assert b.source('agent.py')==b.source('dist/agent.py')
    path=b.HERE/'audit.json'
    audit=b.audit
    report=json.loads(path.read_bytes())
    assert report['sha256']==b.SHA and report['reference']==audit.digest((b.FORK/'agent_v0.py').read_bytes())
    assert not report['new_matches'] and not report['unparsed']
    rows={r['sha256']:r for r in report['comparisons']}
    for attempt in range(6):
        paths=defaultdict(list)
        fresh={}
        for name,data in audit.files():
            h=audit.digest(data)
            paths[h].append(name)
            if h not in rows:fresh[h]=(name,data)
        if fresh:
            print('Measuring',len(fresh),'changed peer hashes',flush=True)
            with patch.object(audit,'files',lambda:iter(fresh.values())):
                delta=b.compare()
            assert {r['sha256'] for r in delta['comparisons']}==fresh.keys()
            for k in ('reference','sha256','reachable','changed','since_v15','total'):
                assert report[k]==delta[k]
            rows.update({r['sha256']:r for r in delta['comparisons']})
            continue
        result=[dict(rows[h],paths=sorted(names)) for h,names in sorted(paths.items())]
        count=sum(len(r['paths']) for r in result)
        assert not any('error' in r or r['new_function_matches'] or r['new_paragraph_matches'] for r in result)
        report.update(comparisons=result,paths=count,peers=len(result))
        path.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
        print('Measured',count,'paths',len(result),'hashes',flush=True)
        return
    raise RuntimeError('Peer files changed during each refresh')

if __name__=='__main__':
    assert __debug__ and Path.cwd()==b.ROOT
    sync()
