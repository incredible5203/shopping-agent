"""Verify the frozen baseline, replay records, local candidate and per-case non-regression conditions."""
from pathlib import Path
from collections import Counter
import json,lzma,zipfile,runpy,sys,tempfile,subprocess
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=K.parent
F=A.parent
V=runpy.run_path(str(A/'v125-plan/evidence-Codex.py'))
pin=V['chosen']
chosen='cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246'
commit='ac2ba9ffc86a7df6bc4c27b4ba9a4ec2928926c6'
archive=K/'observations-Codex.zip'
sha,pack,line,rows,errors=[V[k]for k in ('sha','pack','line','rows','errors')]
capture='--capture'in sys.argv
def install(name,b):
    if capture:(K/name).write_bytes(b)
    assert (K/name).read_bytes()==b,name
panels=V['panels']
history=V['history']
extra=[v for v in V['extra']if not v.startswith('relations-')]+['direction','confirm','relations-growth','relations-case','relations-combined','relations-share']
groups={'fees':('fees','fees',['fees','freight']),'separate':('alternative','probes','joint omission challenge extra mixed-flush mixed-proved'.split()),
        'final':('proposed','new',extra),'history':('history','history',history)}
def emit(t):
    with zipfile.ZipFile(archive,'w')as z:
        def put(name,b):
            if name in z.NameToInfo:
                assert z.read(name)==b
                return
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_STORED if name.endswith('.xz')else zipfile.ZIP_DEFLATED)
        for group,(folder,out,names)in groups.items():
            put(group+'/meta.json',(t/folder/'meta.json').read_bytes())
            for name in names:
                path=t/out/(name+'-Codex.json')
                data=path.read_bytes()
                h=json.loads(data)['archive']
                raw=path.with_suffix('.json.xz').read_bytes()
                assert sha(raw)==h,name
                put(group+'/'+name+'.json',data)
                put('rows/'+h+'.xz',raw)
        put('final/peer.txt',(t/'new/peer.log').read_bytes())
def regenerate(t,z):
    q=t/'proposed'
    base=F/'agent_v125.py'
    scripts=[('final','trials',base,q),('separate','alternatives',q,t/'alternative')]
    for group,script,source,folder in scripts:
        meta=runpy.run_path(str(K/(script+'-Codex.py')))['build'](source,folder)
        assert meta==json.loads(z.read(group+'/meta.json'))
    fees=runpy.run_path(str(K/'fees-Codex.py'))['build'](q,t/'fees')
    assert fees==json.loads(z.read('fees/meta.json'))
    assert base.read_bytes()==(q/'arms/base.py').read_bytes()
    assert sha((q/'arms/combined.py').read_bytes())==chosen
def previous(z,prog):
    result={}
    with zipfile.ZipFile(V['archive'])as old:
        for name in history:
            k='history/'+name
            a=json.loads(old.read(k+'.json'))
            b=json.loads(z.read(k+'.json'))
            if a['archive']==b['archive']:
                assert old.read('rows/'+a['archive']+'.xz')==z.read('rows/'+b['archive']+'.xz')
                result[name]={'identical':True}
            else:
                x,y=rows(old,k),rows(z,k)
                assert x['programs']['selected']['sha256']==pin
                x['programs']['selected']=prog
                assert x==y,name
                result[name]={'roles_only':True}
    return result
def check_direction(z):
    d=rows(z,'final/direction')
    r=d['rows']
    assert len(d['inputs'])==678 and not r['share']
    assert set(r['combined'])==r['growth'].keys()|r['case'].keys()
    assert not r['growth'].keys()&r['case'].keys()
    assert r['combined']==r['growth']|r['case']
    for k,data in r['base'].items():
        mode,have,want,source,view=d['inputs'][k]
        old=data['before']
        target=want if mode=='set'else have+want if mode.lower()=='add'else have-want
        assert data['seller'].get('hall-08',0)==(target if data['dispatched']else have),(k,data['seller'])
        assert data['growth']==(target>have)
        expected=target<=have or source in ('right','shipping','revived','retired')
        assert expected==data['expected']and data['correct']==(expected==data['dispatched'])
        if k not in r['combined']:continue
        row=r['combined'][k]
        assert not expected and row['correct']and not row['dispatched']
        assert old==row['before']and row['seller']==old['seller']and row['step']==old['step']
        assert old['proof']['state']=='confirmed'and old['attr']['material']=='plastic'
        if k in r['growth']:
            assert mode=='set'and (view in ('fresh','newword')or view=='duplicate'and have==0 and old['view']['lines']==[])and old['seen']>=0 and old['local']==old['seller']
        else:assert mode in ('Add','ADD')
    for key in ('set/3/1/wrong/fresh','REMOVE/3/1/wrong/reverse','set/1/1/wrong/fresh'):
        assert r['base'][key]['correct']and key not in r['combined']
def observe(r):
    v=r.get('visit',r)
    e=v.get('effort',{})
    return [v.get('result',v).get('charge',0),len(v.get('prompts',[]))+e.get('models',0),
             len(v.get('contacts',v.get('messages',[]))),len(v.get('actions',[])),e.get('cost',0)]
def verify():
    base=(F/'agent_v125.py').read_bytes()
    assert sha(base)==pin and base==subprocess.check_output(['git','show',commit+':'+str(F/'agent_v125.py')])
    cards=[line('group','panel','arm','n','correct','gain','lost','new_categories','changed','requests','contacts','steps','micro_USD')]
    effects=[line('group','panel','arm','case','prior_errors','trial_errors','charge_before','charge_after','models_delta','contacts_delta','steps_delta','cost_delta')]
    findings={}
    with zipfile.ZipFile(archive)as z:
        assert z.testzip()is None
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:regenerate(Path(d),z)
        def card(group,panel):return json.loads(z.read(group+'/'+panel+'.json'))
        prog=card('final','meta')['combined']
        assert prog==dict(sha256=chosen,bytes=899652,room=347)
        assert card('history','meta')['selected']==prog
        for group,(_,_,names)in groups.items():
            meta=card(group,'meta')
            if group!='history':assert meta['base']['sha256']==pin
            for n in names:
                d=card(group,n)
                h=d['archive']
                assert sha(z.read('rows/'+h+'.xz'))==h
                for m,source in d.get('programs',{}).items():assert meta[m]==source,(group,n,m)
                if 'program'in d:assert d['program']in meta.values(),(group,n)
                if group=='history':continue
                if n.startswith('mixed-'):
                    scores={n[6:]:d['by']['all']}
                elif n=='money':
                    scores={arm+'/'+panel:g[panel]for arm,g in d['by'].items()for panel in ('boundary','extended')}
                else:
                    scores={arm:vals.get('all',vals)for arm,vals in d.get('by',{}).items()if isinstance(vals,dict)}
                for arm,v in scores.items():
                    if 'n'not in v or'correct'not in v:continue
                    get=lambda *ks:next((v[k]for k in ks if k in v),'')
                    lost=get('lost')
                    new=get('new','new_error')
                    gain=get('gain','gained')
                    cards.append(line(group,n,arm,v['n'],v['correct'],gain,lost,new,get('changed'),get('model','calls','models'),get('contacts','asks'),get('steps'),v.get('micro',v.get('cost_micro','-'))))
                    if group=='final'and arm.split('/')[-1]=='combined':
                        assert not lost and not new,(n,arm,v)
                        findings[n+'/'+arm]=[v['correct'],v['n']]
                if n.startswith(('mixed-','relations-'))or n in ('confirm','revision-state','stale','caps','isolated','watch','replacement','dispatch','expiry','resources','money'):continue
                data=rows(z,group+'/'+n)
                obs=data['rows']
                prior=obs['base']
                for arm,arm_rows in obs.items():
                    if arm=='base':continue
                    assert not arm_rows.keys()-prior.keys()
                    for key,v in arm_rows.items():
                        w=prior[key]
                        if v==w:continue
                        before,after=errors(w),errors(v)
                        a,b=observe(w),observe(v)
                        delta=[r-l for l,r in zip(a,b,strict=True)]
                        if before!=after or any(delta):
                            effects.append(line(group,n,arm,key,','.join(before),','.join(after),a[0],b[0],*delta[1:]))
                        if group=='final'and arm in ('share','combined'):
                            assert arm=='combined'and n in ('direction','merchants')and before and not after,(n,key,arm)
                            assert delta[0]<=0 and max(delta[1:])<=0,(n,key,delta)
                            if 'visit'in w:
                                for k in ('cart','accepted','writes'):
                                    assert w['visit']['result'][k]==v['visit']['result'][k],(n,key,k)
        for n in panels:
            s=card('final',n)['by']['combined']['all']
            assert s['correct']==s['n']and not s['more'],n
        for n in ('entry','tariffs','orders','more','validation','edge','transfer'):
            assert not card('final',n)['by']['combined']['all']['changed']
        check_direction(z)
        assert card('final','confirm')['totals']=={a:dict(n=678,correct=v)for a,v in [('base',486),('combined',536)]}
        assert len(rows(z,'final/confirm'))==24
        r=rows(z,'final/direction')['rows']
        compact={}
        for k,v in r['base'].items():
            sig=pack([v['before'],v['expected'],v['growth']])
            delta=(int(v['correct']),int(k in r['combined']))
            assert compact.setdefault(sig,delta)==delta
        assert (len(compact),sum(a for a,b in compact.values()),sum(b for a,b in compact.values()))==(464,352,17)
        fee=card('fees','fees')['by']
        freight=card('fees','freight')['by']
        for arm in ('conditional','joint'):
            assert fee[arm]['all']['correct']==512 and fee[arm]['all']['gain']==16
            assert freight[arm]['0']['lost']==16 and freight[arm]['23']['gain']==16
        for n in ('fees','freight'):assert not rows(z,'fees/'+n)['rows']['combined']
        paid=rows(z,'fees/freight')['rows']['base']
        for key,row in paid.items():
            if not key.startswith('0/'):continue
            other=paid['23/'+key[2:]]
            prior=lambda v:v['actions'][:next(i for i,x in enumerate(v['actions'])if x['role']=='cart')]
            assert prior(row)==prior(other)
        assert card('final','mixed-combined')['by']['all']['correct']==3880
        assert card('final','mixed-combined')['digest']==card('final','mixed-share')['digest']
        assert card('final','isolated')['cases']==3880 and card('final','caps')['cases']==520
        assert card('final','caps')['states']==1880
        resources=rows(z,'final/resources')['rows']
        for mode in ('direct','account','expensive'):assert resources[mode+'/base']==resources[mode+'/combined']
        for n,before,after in [('merchants',57,59),('direction',486,536)]:
            summary=card('final',n)['by']
            assert summary['base']['all']['correct']==before and summary['combined']['all']['correct']==after
            assert not summary['combined']['all']['lost']and not summary['combined']['all']['more']
        d=card('final','direction')['by']
        for name,lost in [('blind',81),('empty',4),('stock',10)]:assert d[name]['all']['lost']==lost
        assert d['case']['all']['gain']==24 and d['growth']['all']['gain']==26
        for n,count in [('joint',40),('omission',32)]:
            a=card('separate',n)['by']
            assert a['renew']['all']['new']==count and not a['proved']['all']['new']
        assert card('final','retry')['by']['cut']['all']['lost']==28
        assert card('final','watch')['n']==24 and card('final','replacement')['n']==32
        assert card('final','stale')['changed']
        assert card('final','dispatch')['by']['base']==card('final','dispatch')['by']['combined']
        m=rows(z,'final/money')
        assert m['base']==m['share']==m['combined']
        peer=z.read('final/peer.txt').decode().splitlines()
        assert peer[0].startswith('artifact '+chosen)and peer[-1]=='worst 0'and len(peer)>=202
        assert all(r.endswith(' 0 0')for r in peer[1:-1])
        for arm in ('growth','case','share','combined'):
            mapped=card('final','relations-'+arm)
            assert sum(mapped['mapped'].values())==20144
            assert not mapped['graph']['unresolved']and mapped['graph']['fields']==621
            assert mapped['program']==card('final','meta')[arm]
        links=rows(z,'final/relations-combined')
        assert not links['graph']['unresolved']and links['graph']['source']==chosen
        frozen=json.loads(lzma.decompress((A/'v125-build/graph-Codex.json.xz').read_bytes()))
        def checked(g):
            return Counter((owner.split('@')[0],name)for owner,scope in g['code'].items()
                for name,sites in scope['names'].items()for l,c,op in sites if op=='LOAD_FAST_CHECK')
        before,after=map(checked,(frozen,links['graph']))
        assert before==after
        mapping=runpy.run_path(str(K/'links-Codex.py'))['tables'](links,globals())
        past=previous(z,prog)
        print('history',past,flush=True)
        for file,items in [('experiments',cards),('effects',effects)]:
            install(file+'-Codex.tsv',('\n'.join(items)+'\n').encode())
        files={f.name:sha(f.read_bytes())for f in sorted(K.iterdir())if f.suffix in ('.py','.tsv','.xz')}
        record=dict(control=pin,commit=commit,program=prog,selected='final/combined',files=files,archive=sha(archive.read_bytes()),
             history=past,panels=findings,bindings=card('final','relations-combined')['mapped'],mapping=mapping,
             groups={k:v[2]for k,v in groups.items()},reports=sum(len(v[2])for v in groups.values()),peers=len(peer)-2)
        install('decision-Codex.json',pack(record))
        print('verified',prog,record['reports'],mapping,flush=True)
if __name__=='__main__':
    if capture:emit(Path(sys.argv[1]))
    verify()
