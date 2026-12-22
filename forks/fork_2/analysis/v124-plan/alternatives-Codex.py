"""Recheck quantity and renewal shortcuts in isolation against this frozen version."""
from pathlib import Path
import runpy,sys
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'controls-Codex.py'))
T,P=X['T'],X['P']
def main(q,d):
    env=T['adapt'](P/'diagnostics-Codex.py',[('agent_v122.py','agent_v123.py'),('in body.splitlines()','in s.splitlines()')])
    env['T']=dict(env['T'],PIN=X['V']['chosen'])
    env['build'](q,d)
    runpy.run_path(str(P/'proof-Codex.py'))['build'](d)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
