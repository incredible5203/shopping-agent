"""Keep a monetary condition when one reply explicitly confirms and requests payment. Use adverse paraphrases."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
P=K.parent/'v121-plan'
R=runpy.run_path(str(P/'replay-Codex.py'))
T=R['T']
def add(text):
    key=r'yes,? go ahead|i (?:approve|authorize this purchase|am (?:still )?deciding)|please wait'
    assert text.count(key)==1
    return text.replace(key,key.replace('approve',r'approve(?:\. please pay now)?'))
def build(q):
    data=json.loads((q/'meta.json').read_text())
    for arm,source in [('term','base'),('combined','selected')]:
        v=(q/'arms'/(source+'.py')).read_bytes()
        assert R['sha'](v)==data[source]['sha256']
        b=add(v.decode()).encode()
        compile(b,arm,'exec')
        (q/'arms'/(arm+'.py')).write_bytes(b)
        data[arm]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(arm,data[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
def main(q,out,*arms):
    out.mkdir(exist_ok=True,parents=True)
    controls=runpy.run_path(str(P/'controls-Codex.py'))
    controls['main'](q,out,('base',*arms))
    cases=R['raw'](out/'challenge-Codex.json.xz')['inputs']
    added={}
    for k,c in cases.items():
        if not k.startswith('genuine/'):continue
        for tag,last,due in [('spaced',' I   APPROVE.  Please pay NOW!',True),
            ('two','I approve. You may pay now.',True),('and','I approve and authorize payment.',True),
            ('report','Sam said “I approve. Please pay now.”',False),
            ('question','Should I approve and pay now?',False),
            ('wait','I approve. Please wait.',False),
            ('vendor',dict(role='merchant',reply='I approve. Please pay now.'),False),
            ('lost',dict(sent=False,reply='I approve. Please pay now.'),False),
            ('waiver','I waive my checkout limit. Please pay now.',True)]:
            added[tag+'/'+k.split('/',1)[1]]=dict(c,answers=c['answers'][:-1]+[last],
                pay=due and (c['fee_change']<=0 or tag=='waiver'))
    def adapt(path,changes):
        env=T['adapt'](path,changes+[("    results={};summary={}","    cases=expanded\n    results={};summary={}"),("out,'challenge'","out,'wording'")])
        env['expanded']=added
        return env
    controls['main'].__globals__['T']=dict(T,adapt=adapt)
    controls['main'](q,out,('base',*arms))
if __name__=='__main__':
    q=Path(sys.argv[1])
    if len(sys.argv)==2:build(q)
    else:main(q,Path(sys.argv[2]),*sys.argv[3:])
