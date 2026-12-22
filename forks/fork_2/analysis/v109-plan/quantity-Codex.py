"""Measure the scope of the quantity parser independently from approval and receipt changes."""
from pathlib import Path
from collections import Counter
import json,lzma,runpy,sys
J=Path(__file__).resolve().parent
A=J.parent
V=runpy.run_path(str(J/'backlog-Codex.py'))
read,sha,pack,M=[V[x]for x in ('read','sha','pack','M')]
L=runpy.run_path(str(J/'ledger-Codex.py'))
def collect(root):
    controls=runpy.run_path(str(A/'v90-plan/change-Codex.py'))['contracts']()
    eq=runpy.run_path(str(A/'v88-plan/equivalence-Codex.py'))
    controls['pairs']=eq['contracts']()
    paths={a:root/f'arms/{a}.py'for a in ('base108','ready')}
    sources={}
    for n,p in paths.items():
        src=p.read_text()
        assert sha(src.encode())==read(root/'meta.json')[n]['sha256']
        k="4:'four',5:'five'}"
        assert src.count(k)==1
        trial=src.replace(k,"4:'four',5:'five',6:'six',7:'seven',8:'eight',9:'nine',10:'ten'}")
        t=root/f'quantity-{n}.py'
        t.write_text(trial)
        sources[n]=p
        sources[n+'-numbers']=t
    pairs={n:eq['R']['FIX']['load'](str(p))for n,p in sources.items()}
    for n,p in sources.items():assert p.stat().st_size<900000
    bad={}
    for row in (J/'backlog-Codex.tsv').read_text().splitlines()[1:]:
        n,k,e,*_=row.split('\t')
        bad[n,k]=e.split(' + ')
    out={}
    for panel,cs in controls.items():
        api=eq['R']if panel in ('museum','pairs')else M['L']
        rows=out[panel]={}
        for k,c in cs.items():
            if panel=='pairs'and not k.startswith(('digit/','spoken/')):continue
            if panel!='pairs'and (panel,k)not in bad and not k.endswith('/direct/pay'):continue
            rec=rows[k]=dict(request=c['request'],answers=c['answers'],target=c['expected'],arms={})
            for name,pair in pairs.items():
                t=api['visit'](pair,c)
                issues=sorted(set(api['errors'](c,t)))
                if name in ('base108','ready'):assert issues==bad.get((panel,k),[]),(panel,k,name,issues)
                rec['arms'][name]=dict(errors=issues,result=t['result'],effort=t['effort'],contacts=t['contacts'],actions=[a['role']for a in t['actions']])
        print(panel,len(rows),flush=True)
    records={}
    cases=[('pairs','spoken/eight/arrival/direct/delta'),('pairs','digit/eight/arrival/direct/delta'),('pairs','digit/eight/refused/direct/set'),('pairs','digit/eight/restart/direct/delta')]
    for panel in ('lighting','museum','fresh','continuation'):
        for issue in ('unauthorized payment','unauthorized edit'):
            k=next((k for k in out[panel]if issue in bad.get((panel,k),[])),None)
            if k:cases.append((panel,k))
    for panel,k in cases:
        api=eq['R']if panel in ('museum','pairs')else M['L']
        c=controls[panel][k]
        group=records[panel+'/'+k]={}
        for name in ('base108','base108-numbers'):
            pair=api['FIX']['load'](str(sources[name]))
            log=L['trace'](pair)
            t=api['visit'](pair,c)
            assert t['result']==out[panel][k]['arms'][name]['result']
            group[name]=[e for e in log if e['name']in ('read_budget','request_scope','note_reply','purchase_hold','refusal_stands','record_spending','act','checkout_refused')]
    return dict(programs={n:sha(p.read_bytes())for n,p in sources.items()},results=out,examples=records)
def score(raw):
    t=json.loads(lzma.decompress(raw))
    result={}
    for n,g in t['results'].items():
        for k,row in g.items():
            a=row['arms']
            b,x=a['base108'],a['base108-numbers']
            assert a['ready']==b and a['ready-numbers']==x
            e,f=set(b['errors']),set(x['errors'])
            for name in {n,n+'/'+k.split('/')[0]}:
                result.setdefault(name,Counter()).update(n=1,gains=bool(e and not f),lost=bool(f and not e),new=bool(f-e),correct=not e,
                    charges='unauthorized payment'in e,remaining_charges='unauthorized payment'in f,edits='unauthorized edit'in e,remaining_edits='unauthorized edit'in f,
                    contacts=x['contacts']!=b['contacts'],extra=x['effort']['steps']>b['effort']['steps'],changed=x!=b)
    return dict(archive=sha(raw),groups=result,programs=t['programs'])
if __name__=='__main__':
    dst=J/'quantity-Codex.json.xz'
    if len(sys.argv)>1:
        raw=lzma.compress(pack(collect(Path(sys.argv[1]))),preset=3)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(score(raw),sort_keys=True,indent=1)+'\n')
    assert score(dst.read_bytes())==read(dst.with_suffix(''))
