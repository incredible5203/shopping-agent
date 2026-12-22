"""Cross explicit restart and completion with a material conflict. The expectation is fixed by the seller item."""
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
        if name not in ('approval','renew-late','renew-spaced','first-stop','prepare','renew-denied','renew-other','actual-veto'):continue
        for given in (True,False):
            for ok in (True,False):
                variant='/'.join([name,rest,str(ok),str(given),c['detail'],'direct'if key.endswith('direct')else'finish'])
                added[variant]=dict(c,given=given,finish='steel'if ok else'plastic',has=True,
                                    pay=ok and c['pay'],edit=ok and c['edit'])
    env=T['adapt'](T['P']/'conditions-Codex.py',[
        ("title='air'if fresh else'conditions'","title='joint'\n    cases=added"),
        ("arm='joined'if mode=='lookup'else mode","arm='selected'if mode=='lookup'else mode"),
        ("meta['joined'if a=='lookup'else a]","meta['selected'if a=='lookup'else a]")])
    env['added']=added
    for reverse in (False,True):env['study'](q,out,list(arms),True,reverse)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
