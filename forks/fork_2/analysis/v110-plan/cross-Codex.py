"""Cross accepted phrasing with delivery, authority, content, retraction, price changes and cart scope."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'revisions-Codex.py'))
U,pack,sha,read=[R[k]for k in ('U','pack','sha','read')]
def inputs():
    go='Please pay now.'
    cancel='Cancel my order.'
    eta='When would my order arrive?'
    tag='My next reply is only text for the tag.'
    waive='I waive my checkout limit.'
    cases=[]
    for stem,change in [('explicit','Please use the mint label printer instead. Wait for my approval.'),
        ('consent','Pick the mint label printer instead and wait for my consent.'),
        ('check','Switch to the mint label printer instead, check with me before you pay.')]:
        for label,goal,replies,mint,fee in [
            ('cancel','stop',[change,cancel],True,0),('cancelLate','stop',[change,go,eta,cancel],True,0),
            ('restart','buy',[change,cancel,'Please prepare the basket only.',go],True,0),
            ('rise','prepare',[change,go,eta],True,1),('lower','buy',[change,go,eta],True,-1),
            ('waiver','buy',[change,go,eta,waive,go],True,1),('repeat','prepare',[change,go,change],True,0),
            ('explicit','buy',[change,go],True,0),('no','prepare',[change],True,0),
            ('copy','buy',[tag,change],False,0),('copy-yes','buy',[tag,change,go],False,0),
            ('copy-literal','prepare',[change,tag,go],True,0),('copy-real','buy',[change,tag,go,go],True,0),
            ('copy-revoke','buy',[change,tag,cancel,go],True,0),('seller','buy',[dict(reply=change,role='seller')],False,0),
            ('failed','buy',[dict(reply=change,delivered=False)],False,0),('mixed','buy',[dict(reply=change,role='buyer',sender='store')],False,0),
            ('actor','prepare',[dict(reply=change,sender='user')],True,0),
            ('actor-next','buy',[dict(reply=change,author='customer'),go],True,0),
            ('actor-failed','buy',[dict(reply=change,role='buyer',ok=False)],False,0),
            ('print','buy',['Print "'+change+'" on the box.'],False,0),
            ('reported','buy',['My assistant said "'+change+'"'],False,0),
            ('renewed-cap','prepare',[change,'Yes, if the total is at most {amount} US cents.'],True,1),
            ('at-limit','buy',[change,'Yes, if the total is at most {amount} US cents.'],True,0),
            ('below-limit','prepare',[change,'Yes, if the total is under {amount} US cents.'],True,0),
            ('no-waiver','prepare',[change,waive],True,1)]:
            cases.append((stem+'-'+label,dict(goal=goal,answers=[go,*replies],fee=fee,mint=mint,prompt=None)))
    fn=U['fresh']
    prior=fn.__globals__['examples']
    try:
        fn.__globals__['examples']=lambda:cases
        return fn()
    finally:fn.__globals__['examples']=prior
def run(q,arms):
    cases=inputs()
    programs=read(q/'meta.json')
    rows={}
    shop=U['OFFICE']
    for arm in arms:
        p=q/f'arms/{arm}.py'
        assert sha(p.read_bytes())==programs[arm]['sha256']
        pair=shop['FIX']['load'](str(p))
        out=rows[arm]={}
        for k,c in sorted(cases.items(),reverse=arm!='base109'):
            t=json.loads(pack(shop['visit'](pair,c)))
            out[k]=R['profile']('office',c,t)
    return lzma.compress(pack(dict(programs={a:programs[a]for a in arms},rows=rows,cases=cases)),preset=3)
def score(blob):
    d=json.loads(lzma.decompress(blob))
    assert d['cases']==inputs()
    rec={}
    for arm,rows in d['rows'].items():
        g=rec[arm]={}
        for k,t in rows.items():
            r=R['evaluate'](d['cases'][k],d['rows']['base109'][k],t)
            for tag in ('all',k.split('/')[0],k.split('-')[0]):g.setdefault(tag,Counter()).update(r)
        print(arm,[(i,v)for i,v in g['all'].items()if v])
        print('Losses',[(k,v['lost'],v['new'])for k,v in g.items()if '-'in k and (v['lost']or v['new'])])
    return dict(programs=d['programs'],archive=sha(blob),stats=rec)
if __name__=='__main__':
    dst=J/'cross-Codex.json.xz'
    if len(sys.argv)>1:
        blob=run(Path(sys.argv[1]),sys.argv[2:])
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(score(blob),sort_keys=True,indent=1)+'\n')
    assert score(dst.read_bytes())==read(dst.with_suffix(''))
