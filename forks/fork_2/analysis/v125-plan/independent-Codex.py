"""Re-evaluate widening cart stops and restarting on renewed consent against the frozen control."""
from pathlib import Path
import runpy,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
K=Path(__file__).resolve().parent
A=K.parent
L,P=[A/f'v{i}-plan'for i in (123,122)]
R=runpy.run_path(str(K/'replies-Codex.py'))
def main(t):
    q=t/'retained/decision'
    p=t/'standalone'
    out=t/'probes'
    out.mkdir(exist_ok=True)
    env=R['R']['T']['adapt'](L/'diagnostics-Codex.py',[('agent_v122.py','agent_v124.py'),('in body.splitlines()','in s.splitlines()')])
    env['T']=dict(env['T'],PIN=R['T']['PIN'])
    env['build'](q,p)
    runpy.run_path(str(L/'proof-Codex.py'))['build'](p)
    def one(name):
        if name in ('merchants','cross'):script,args=P/(name+'-Codex.py'),['blind','empty']
        elif name in ('challenge','extra'):script,args=K/'replies-Codex.py',[name,'renew','proved']
        elif name=='mixed':script,args=P/'mixed-Codex.py',['flush','renew','empty']
        else:script,args=P/'panels-Codex.py',[name,'renew','empty','proved']
        with (out/(name+'.log')).open('wb')as f:
            subprocess.run(['python3','-IB',script,p,out,*args],stdout=f,stderr=subprocess.STDOUT,check=True)
        print(name,flush=True)
    one('challenge')
    with ThreadPoolExecutor(3)as pool:list(pool.map(one,'mixed merchants cross joint omission extra'.split()))
if __name__=='__main__':main(Path(sys.argv[1]))
