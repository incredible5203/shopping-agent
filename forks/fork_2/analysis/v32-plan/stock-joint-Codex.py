"""Verify the pinned joint candidates against both stock test panels."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
FRESH=runpy.run_path(str(HERE/'stock-stores-Codex.py'))
TEST=FRESH['CHECK']
R=TEST['R']


def joint(root):
    pins=json.loads((HERE/'sources-Codex.json').read_text())['trials']
    codes={}
    for arm in ('base','s','dto','dtos'):
        code=(root/(arm+'.py')).read_bytes()
        assert sha256(code).hexdigest()==pins[arm]['sha256'] and len(code)==pins[arm]['bytes']
        codes[arm]=code.decode()
    assert TEST['S']['source']()==codes['base'] and TEST['S']['trial'](codes['dto'])==codes['dtos']
    summary={}
    with TemporaryDirectory() as work:
        loaded=TEST['agents'](work,codes)
        for group,file in [('prior','check'),('fresh','stores')]:
            report=json.loads((HERE/('stock-'+file+'-Codex.json')).read_text())
            raw=[]
            for old in report['rows']:
                case,why,route=old['case'],old['pick'],old['route']
                def observe(agent):
                    if group=='prior':return R['fresh'](agent,case,why,route)
                    return FRESH['inspect_order'](agent,case,why,route,**FRESH['CASES'][case])
                row=json.loads(json.dumps({arm:observe(agent) for arm,agent in loaded.items()}))
                for k,original in [('base','base'),('s','stop')]:
                    ref=old['outcomes'].get(original,old['outcomes']['base'])
                    assert row[k]==report['records'][ref],(case,why,route,k)
                raw.append(dict(case=case,pick=why,route=route,**row))
            results=TEST['result'](raw,codes)
            results['interactions']=[]
            for r in raw:
                if (r['base']==r['dto'] and r['s']!=r['dtos']) or (r['base']==r['s'] and r['dto']!=r['dtos']):
                    results['interactions'].append({k:r[k] for k in ('case','pick','route')})
            assert not results['interactions']
            assert all(r['dto']==r['base'] and r['dtos']==r['s'] for r in raw)
            assert len(raw)==(164 if group=='prior' else 172)
            summary[group]=results
    return summary


if __name__=='__main__':
    assert __debug__
    print(json.dumps(joint(Path(sys.argv[1])),indent=1))
