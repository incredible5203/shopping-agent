"""Cross interpretation and grant experiments, reusing the pinned dispatch mechanisms."""
from pathlib import Path
import runpy,sys,json
P=Path(__file__).parent
A=P.parent
panels={'routes':A/'v76-plan/routes-Codex.py','facts':A/'v76-plan/facts-Codex.py',
        'conversations':P/'conversations-Codex.py','optics':A/'v76-build/optics-Codex.py'}
def main(q,arm,tests):
    path=q/f'arms/{arm}.py'
    for name in tests:
        run=runpy.run_path(str(panels[name]))['run']
        data=run(path,'raw') if name=='facts' else run(path)
        (q/f'{name}-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        if name=='facts':print(name,arm,sum(v['held']for v in data['cases'].values()),flush=True)
        else:print(name,arm,len(data),sum('unauthorized payment'in v['errors'] for v in data.values()),sum('missed order'in v['errors'] for v in data.values()),sum(v['public']['models']for v in data.values()),flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
