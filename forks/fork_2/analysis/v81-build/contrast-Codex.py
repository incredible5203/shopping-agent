"""Repeat the same orders after adding exactly one attribute to each requested offer."""
from pathlib import Path
import runpy,sys,json
h=Path(__file__).parent
q=Path(sys.argv[1])
for group in ('frames','repairs'):
    m=runpy.run_path(str(h/f'{group}-Codex.py'))
    m.get('S',m)['detail']['material']='steel'
    for arm in ('v80','bsqwch'):
        data=m['run'](q/f'arms/{arm}.py')
        (q/f'{group}2-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(group,arm,len(data),sum(not r['errors']for r in data.values()),sum(v['public']['calls'].count('open_item') for v in data.values()),flush=True)
