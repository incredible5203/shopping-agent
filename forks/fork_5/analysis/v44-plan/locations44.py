"""Compare every executed line and all non-location observations on two newly shifted histories."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *
GROUPS=('paths25','paths26')

def check_delta(k):
    z=packed('delta-'+k+'.json.xz')
    b,a=z['before'],z['after']
    assert len(b)==len(a)==12 and b.keys()==a.keys()
    src=BASE.splitlines()
    trial_src=trial('QLRS').splitlines()
    guards={'Runtime.act':"""if name==self.roles.get('ask') and getattr(self,'closed_questions',False):""",
            'Runtime.dispatch_issue':'if getattr(self,"held_topic",False):'}
    counts=Counter()
    for case in b:
        for name,e in b[case]['events'].items():
            f=a[case]['events'][name]
            left=[src[i-1].strip() for i in e.pop('lines')]
            right=[trial_src[i-1].strip() for i in f.pop('lines')]
            if name in guards and right!=left:
                assert right.count(guards[name])==1
                right.remove(guards[name])
                counts[name]+=1
            assert left==right,(k,case,name)
    assert a==b
    return dict(counts)

if __name__=='__main__':
    with patch.object(sys,'argv',['locations','QLRS']):
        import legacy44 as runner
    p=runner.live.rel
    for k in GROUPS:
        b=p.normalize(p.test(BASE,k))
        z=p.normalize(p.test(trial('QLRS'),k))
        assert b==p.expected(k)
        write('delta-'+k+'.json.xz',dict(before=b,after=z))
        print(k,check_delta(k))
