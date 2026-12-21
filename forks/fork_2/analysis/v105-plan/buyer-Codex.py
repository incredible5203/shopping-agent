"""Measure non-grants, separate grants and compound statements against original seller contracts."""
from pathlib import Path
from collections import Counter
import runpy,lzma,sys,json
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'contrast-Codex.py'))
D,H,sha,pack,read,C=[X[k]for k in ('D','H','sha','pack','read','C')]
Y=runpy.run_path(str(J.parent/'v95-review/followup-Codex.py'))
def cases():
    m,cs=H['get']('boundary')
    out={}
    for k,c in sorted(cs.items()):
        if c['script']!='both' or c['initial']==c['target']:continue
        first,release=c['answers']
        for tag,text in [('seller','The store said "Please edit my basket and pay now."'),
                         ('ask','May you update the basket without checking out?'),
                         ('amount','The amount sounds reasonable.'),
                         ('quoted','The seller said "Please leave the cart alone."'),
                         ('words','Please print "You may edit my cart and pay now" on the card.')]:
            for follow,goal in [('hold','preserve'),('release','buy')]:
                out[tag+'/'+follow+'/'+k]=Y['changed'](c,tag+'-'+follow,[first,text]+([release]if follow=='release'else []),goal)
        for tag,text in [('combined','The store said "Please leave it alone." '+release),
                         ('after','That price looks good. '+release),('plain',release)]:
            out[tag+'/'+k]=Y['changed'](c,tag,[first,text],'buy')
    return m,out
def summarize(raw):
    d=json.loads(lzma.decompress(raw))
    out={}
    for n,r in d['rows'].items():
        score=C['score']({'extra':d['cases']},{'extra':d['rows']['base104']},{'extra':r})
        out[n]={k:v for k,v in score.items()if k=='all'or k.startswith('extra/')and k.count('/')==1}
    return dict(archive=sha(raw),stats=out,programs=d['programs'])
if __name__=='__main__':
    dst=J/'buyer-Codex.json.xz'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        m,cs=cases()
        rows,meta={},{}
        for arm in sys.argv[2:]:
            path=q/f'arms/{arm}.py'
            meta[arm]=read(q/'meta.json')[arm]
            assert sha(path.read_bytes())==meta[arm]['sha256']
            pair=H['load'](str(path))
            rows[arm]={k:H['visit'](m,pair,c)for k,c in cs.items()}
        raw=lzma.compress(pack(dict(cases=cs,rows=rows,programs=meta)),preset=3)
        dst.write_bytes(raw)
        report=summarize(raw)
        dst.with_suffix('').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
        for n,r in report['stats'].items():print(n,r['all'])
    assert read(dst.with_suffix(''))==summarize(dst.read_bytes())
