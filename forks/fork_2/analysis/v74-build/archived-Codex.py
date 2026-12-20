"""Use the established exact-prefix checker with a verified generated source."""
from pathlib import Path
import runpy,sys,json
A=Path('forks/fork_2/analysis')
P=runpy.run_path(str(A/'v74-plan/recorded-Codex.py'))
R=runpy.run_path(str(Path(__file__).with_name('implement-Codex.py')))
def group(job):return P['L']['group'](job)
if __name__=='__main__':
    P['main'].__globals__['group']=group
    source=Path(sys.argv[1])
    assert source.stem=='k' and R['build']()==source.read_text()
    P['G']['build']=lambda arm:R['build']()
    print(json.dumps(P['main'](source,Path(sys.argv[2])),sort_keys=True))
