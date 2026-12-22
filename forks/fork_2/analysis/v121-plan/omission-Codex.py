"""Leave a free-text preference in the model brief while its mandatory literal material is missing."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'replay-Codex.py'))
T=R['T']
def main(q,out,*arms):
    cases=R['raw'](out/'challenge-Codex.json.xz')['inputs']
    added={}
    for key,c in cases.items():
        name,rest=key.split('/',1)
        if name not in ('approval','renew-late','renew-spaced','first-stop','prepare','renew-denied'):continue
        for wished in (False,True):
            for ok in (True,False):
                variant='/'.join([name,rest,str(ok),str(wished)])
                added[variant]=dict(c,given=False,wished=wished,finish='steel'if ok else'plastic',has=True,
                                    pay=ok and c['pay'],edit=ok and c['edit'])
    env=T['adapt'](T['P']/'conditions-Codex.py',[
        ("title='air'if fresh else'conditions'","title='omission'\n    cases=added"),
        ("brief=s.ask_brief()","brief=s.ask_brief()\n            if c['wished']:brief['wishes']=['nice looking']")])
    env['added']=added
    for reverse in (False,True):env['study'](q,out,list(arms),True,reverse)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
