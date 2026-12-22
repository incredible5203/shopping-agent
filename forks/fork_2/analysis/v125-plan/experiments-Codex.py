"""Reproduce the failed alternatives and individual component experiments in disposable storage."""
from pathlib import Path
import runpy,subprocess as sp,sys
K=Path(__file__).resolve().parent
A=K.parent
E=runpy.run_path(str(K/'evidence-Codex.py'))
def build(t):
    for group,script in zip(('first','scope','grammar','response','sentence','quote','final'),
                ('trials','scoped','selection','refine','approved','confirm','decision-source'),strict=True):
        q=t/E['groups'][group][0]
        runpy.run_path(str(K/(script+'-Codex.py')))['build'](A.parent/'agent_v124.py'if group=='first'else t/'next',q)
    E['interim'](t)
def alternatives(t):
    for group in ('first','scope','grammar','response','sentence','quote','intermediate'):
        src,dest,panels=E['groups'][group]
        q,out=t/src,t/dest
        out.mkdir(parents=True,exist_ok=True)
        for panel in panels:
            if panel.startswith('mixed-'):
                args=[A/'v122-plan/mixed-Codex.py',q,out,panel[6:]]
            elif panel=='money':
                args=[K/'money-Codex.py',q,out,'share','rounding','exact','combined']
            else:
                arms={'first':'share blind focused retain pending combined',
                      'response':'hold reply action combined',
                      'scope':('allow scoped combined'if panel=='transfer2'else'suspend retain allow scoped combined')}
                args=[K/'replies-Codex.py',q,out,panel,*arms.get(group,'share terms hold reply exact combined').split()]
            sp.run(['python3','-IB',*args],check=True)
if __name__=='__main__':dict(build=build,alternatives=alternatives)[sys.argv[2]](Path(sys.argv[1]))
