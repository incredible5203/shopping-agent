"""Discriminate held quantities and edit epochs. Cross literal replies with separate, explicit grants."""
from pathlib import Path
from types import SimpleNamespace
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'contrast-Codex.py'))
read,sha,pack,H,G,C=[X[k]for k in ('read','sha','pack','H','G','C')]
def cases():
    m,cs=H['get']('boundary')
    rows={}
    for k,c in sorted(cs.items()):
        if c['script']!='both'or c['initial']==c['target']:continue
        first,release=c['answers']
        for name,text in [('card','My card should read “Yes, pay now.”'),('tag','The tag should say "Please change my basket and pay now."'),
                          ('outside','Please put "Pay now" on the sign.'),('reported','The label says “Please pay now.”')]:
            for tag,answers,goal in [('only',[first,text],'preserve'),('next',[first,text,release],'buy'),('clause',[first,text+' '+release],'buy')]:
                rows[name+'-'+tag+'/'+k]=G['B']['changed'](c,name+'-'+tag,answers,goal)
    return m,rows
def unit(cls):
    # The unmodified finished-episode branch is a sentinel for reaching the inherited guards.
    results={}
    for key,rev,qty,fixed,active in [('same',5,1,True,True),('count',5,2,True,True),
        ('new-turn',7,1,True,True),('released',7,2,False,True),('absent',7,2,False,False)]:
        obj=SimpleNamespace(finished=True,cart_at=rev,cart_rule=(2,fixed),held_cart=lambda:{'item':qty},condition_hold=lambda:'held')
        if active:obj.fixed_at=(5,{'item':1})
        results[key]=cls.purchase_hold(obj)
    return results
def capture(q):
    m,cs=cases()
    samples={}
    for name in ('base105','inscribed','stable','both','label'):
        p=q/f'arms/{name}.py'
        meta=read(q/'meta.json')[name]
        assert sha(p.read_bytes())==meta['sha256']
        pair=H['load'](str(p))
        rows={k:H['visit'](m,pair,c)for k,c in sorted(cs.items(),reverse=name=='stable')}
        samples[name]=dict(rows=rows,program=meta,unit=unit(pair[0].Loom))
    return lzma.compress(pack(dict(inputs=cs,results=samples)),preset=3)
def report(raw):
    d=json.loads(lzma.decompress(raw))
    r=d['results']
    b=r['base105']['rows']
    assert len(b)==576
    seen={}
    for arm,data in r.items():
        assert data['program']==read(J/'contrast-Codex.json')['programs'][arm]
        stats=C['score']({'extra':d['inputs']},{'extra':b},{'extra':data['rows']})
        seen[arm]=dict(unit=data['unit'],stats={k:v for k,v in stats.items()if k=='all'or k.count('/')==1})
    assert {k for k,v in r['stable']['unit'].items()if v=='held'}=={'count','new-turn'}
    assert r['stable']['rows']==r['label']['rows']==r['both']['rows']
    assert r['inscribed']['unit']==r['stable']['unit']
    return dict(archive=sha(raw),arms=seen)
if __name__=='__main__':
    dst=J/'literal-Codex.json.xz'
    if len(sys.argv)>1:
        raw=capture(Path(sys.argv[1]))
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(report(raw),sort_keys=True,indent=1)+'\n')
    doc=report(dst.read_bytes())
    assert doc==read(dst.with_suffix(''))
    for key,row in doc['arms']['inscribed']['stats'].items():print(key,*(row[k]for k in ('n','correct','gains','lost','new','charges','missed','forbidden_ops')))
