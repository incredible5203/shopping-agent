"""Verify the frozen baseline, replay records, local candidate and per-case non-regression conditions."""
from pathlib import Path
from collections import Counter
import json,lzma,zipfile,runpy,sys,tempfile,subprocess
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=K.parent
F=A.parent
V=runpy.run_path(str(A/'v124-plan/evidence-Codex.py'))
pin=V['chosen']
chosen='b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d'
commit='fa4a58965a329458a4f007ad4ea1dd8cb3101d75'
archive=K/'observations-Codex.zip'
sha,pack,line,rows,errors=[V[k]for k in ('sha','pack','line','rows','errors')]
capture='--capture'in sys.argv
def install(name,b):
    if capture:(K/name).write_bytes(b)
    assert (K/name).read_bytes()==b,name
panels='fresh language separate shifts transfer2 reserve independent'.split()
extra=V['panels']+['relations-'+v for v in ('hold','terms','reply','exact')]+['revision-state','mixed-share','relations-share','replacement','money','language','shifts','transfer2','reserve','independent']
history='products approval constraints selected-revisions full-selected screen-selected dialogue'.split()
groups={
    'first':('next','out',panels[:4]),
    'scope':('second','scoped',panels[:5]+['money']),
    'grammar':('decision','checked',panels[:6]+['mixed-combined']),
    'response':('variant','refined',panels[:6]+['mixed-'+k for k in ('hold','reply','action','terms','exact')]),
    'sentence':('finalpick/decision','finalpick/checked',panels[:6]+['mixed-combined']),
    'quote':('retained/decision','retained/checked',panels+['mixed-combined']),
    'intermediate':('confirmed/decision','confirmed/checked',['separate','independent']),
    'separate':('standalone','probes','merchants cross joint omission challenge extra mixed-renew mixed-empty mixed-flush'.split()),
    'final':('reviewed/decision','reviewed/checked',extra),
    'history':('reviewed/subsequent','reviewed/subsequent',history)}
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
        put('final/peer.txt',(t/'reviewed/checked/peer.log').read_bytes())
def regenerate(t,z):
    for group,script in zip(('first','scope','grammar','response','sentence','quote','final'),
                ('trials','scoped','selection','refine','approved','confirm','decision-source'),strict=True):
        q=t/groups[group][0]
        runpy.run_path(str(K/(script+'-Codex.py')))['build'](F/'agent_v124.py'if group=='first'else t/'next',q)
        assert json.loads((q/'meta.json').read_bytes())==json.loads(z.read(group+'/meta.json'))
    interim(t)
    assert json.loads((t/'confirmed/decision/meta.json').read_bytes())==json.loads(z.read('intermediate/meta.json'))
    env=runpy.run_path(str(K/'independent-Codex.py'))
    create=env['R']['R']['T']['adapt'](env['L']/'diagnostics-Codex.py',[('agent_v122.py','agent_v124.py'),('in body.splitlines()','in s.splitlines()')])
    create['T']=dict(create['T'],PIN=pin)
    create['build'](t/'retained/decision',t/'standalone')
    runpy.run_path(str(env['L']/'proof-Codex.py'))['build'](t/'standalone')
    assert json.loads((t/'standalone/meta.json').read_bytes())==json.loads(z.read('separate/meta.json'))
def interim(t):
    env=runpy.run_path(str(K/'replies-Codex.py'))['R']['T']['adapt'](K/'decision-source-Codex.py',[("|never |will |may |'),","|never |will |may '),")])
    env['build'](t/'next',t/'confirmed/decision')
def previous(z,prog):
    result={}
    with zipfile.ZipFile(V['archive'])as old:
        for name in history:
            ref='history/projected/'+name+'-Codex'
            trial='history/'+name
            a=json.loads(old.read(ref+'.json'))
            b=json.loads(z.read(trial+'.json'))
            if a['archive']==b['archive']:
                assert old.read('rows/'+a['archive']+'.xz')==z.read('rows/'+b['archive']+'.xz')
                result[name]={'identical':True}
                continue
            x,y=rows(old,ref),rows(z,trial)
            if 'programs'in x:
                assert x['programs']['selected']['sha256']==pin
                x['programs']['selected']=prog
                assert x==y,name
                result[name]={'roles_only':True}
                continue
            assert name in ('products','selected-revisions'),(name,list(x)[:4])
            if name=='selected-revisions':
                expanded=rows(z,'final/revision-state')
                changes=expanded.pop('changes')
                assert expanded==dict(base=x,combined=y)
                for key,deltas in changes.items():
                    for i,attr,before,after,opening in deltas:
                        if attr=='ceiling':assert before is None and after==opening
                        elif attr=='guard':assert before is False and after is True
                        elif attr=='mandate':assert before==''and after=='hold'
                        else:raise AssertionError((key,attr,before,after))
                result[name]=json.loads(z.read('final/revision-state.json'))['counts']
                continue
            count=Counter()
            assert x.keys()==y.keys()
            for group,examples in x.items():
                records=y[group]
                if examples.keys()!=records.keys():
                    assert group=='lighting',group
                    get=runpy.run_path(str(A/'v111-plan/products-Codex.py'))['load']
                    p=A/'v90-plan'
                    base=get(p/'change-Codex.json.xz')['rows']['v89'][group]
                    for file in (p/'change-wait-Codex.json.xz',A/'v93-plan/survival-Codex.json.xz',A/'v110-build/survival-Codex.json.xz'):
                        base.update(get(file)[group])
                    digest=json.loads((A/'v110-build/survival-Codex.json').read_bytes())['panels'][group]['current']
                    sign=runpy.run_path(str(A/'v111-plan/products-Codex.py'))['pack']
                    assert sha(sign(base))==digest
                    examples=base|examples
                    records=base|records
                assert examples.keys()==records.keys()
                for key,before in examples.items():
                    after=records[key]
                    if before==after:continue
                    count['visits']+=1
                    for l,r in zip(before['states'],after['states'],strict=True):
                        if l==r:continue
                        if l['guard']!=r['guard']:
                            assert l['guard']is False and r['guard']is True
                            l['guard']=True
                            count['guard']+=1
                        if l['ceiling']!=r['ceiling']:
                            assert l['ceiling']is None and r['ceiling']==before['states'][0]['ceiling']
                            l['ceiling']=r['ceiling']
                            count['ceiling']+=1
                    assert before==after,(name,group,key)
            result[name]=dict(count)
    return result
def observe(r):
    v=r.get('visit',r)
    e=v.get('effort',{})
    return [v.get('result',v).get('charge',0),len(v.get('prompts',[]))+e.get('models',0),
             len(v.get('contacts',v.get('messages',[]))),len(v.get('actions',[])),e.get('cost',0)]
def verify():
    base=(F/'agent_v124.py').read_bytes()
    assert sha(base)==pin and base==subprocess.check_output(['git','show',commit+':'+str(F/'agent_v124.py')])
    cards=[line('group','panel','arm','n','correct','gain','lost','new_categories','changed','requests','contacts','steps','micro_USD')]
    effects=[line('group','panel','arm','case','prior_errors','trial_errors','charge_before','charge_after','models_delta','contacts_delta','steps_delta','cost_delta')]
    findings={}
    with zipfile.ZipFile(archive)as z:
        assert z.testzip()is None
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:regenerate(Path(d),z)
        def card(group,panel):return json.loads(z.read(group+'/'+panel+'.json'))
        prog=card('final','meta')['combined']
        assert prog==dict(sha256=chosen,bytes=899989,room=10)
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
                if n.startswith(('mixed-','relations-'))or n in ('revision-state','stale','caps','isolated','watch','replacement','dispatch','expiry','resources','money'):continue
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
                            assert arm!='share'and not(set(after)-set(before)),(n,key,arm)
                            assert delta[0]<=0 and max(delta[1:])<=0,(n,key,delta)
                            if 'visit'in w:
                                for k in ('cart','accepted','writes'):
                                    assert w['visit']['result'][k]==v['visit']['result'][k],(n,key,k)
        for n in panels:
            s=card('final',n)['by']['combined']['all']
            assert s['correct']==s['n']and not s['more'],n
        for n in ('entry','tariffs','orders','more','validation','edge','transfer'):
            assert not card('final',n)['by']['combined']['all']['changed']
        assert card('grammar','mixed-combined')['by']['all']['lost']==192
        assert card('quote','independent')['by']['combined']['all']['lost']==40
        assert card('final','mixed-combined')['by']['all']['correct']==3880
        assert card('final','mixed-combined')['digest']!=card('final','mixed-share')['digest']
        assert card('final','isolated')['cases']==3880
        assert card('final','caps')['cases']==520
        details=rows(z,'final/caps')
        assert Counter(k for steps,value in details.values()for i,k in steps)=={'guard':956,'ceiling':924}
        assert card('final','caps')['states']==1880
        resources=rows(z,'final/resources')['rows']
        for mode in ('direct','account','expensive'):
            assert resources[mode+'/base']==resources[mode+'/combined']
        assert card('intermediate','separate')['by']['combined']['all']['payment']==8
        assert card('separate','joint')['by']['renew']['all']['new']==40
        assert card('separate','omission')['by']['renew']['all']['new']==32
        assert card('separate','merchants')['by']['blind']['all']['lost']==4
        assert card('final','retry')['by']['cut']['all']['lost']==28
        assert card('final','watch')['n']==24 and card('final','replacement')['n']==32
        assert card('final','stale')['changed']
        assert card('final','dispatch')['by']['base']['price']['correct']+7==card('final','dispatch')['by']['combined']['price']['correct']
        m=card('final','money')['by']
        for k,g in [('boundary',7),('extended',5)]:
            assert m['combined'][k]['gain']==g and m['combined'][k]['lost']==0
            assert m['exact'][k]==m['combined'][k]
        assert card('scope','money')['by']['rounding']['extended']['lost']==23
        peer=z.read('final/peer.txt').decode().splitlines()
        assert peer[0].startswith('artifact '+chosen)and peer[-1]=='worst 0'and len(peer)>=202
        assert all(r.endswith(' 0 0')for r in peer[1:-1])
        for arm in ('hold','terms','reply','exact','share','combined'):
            mapped=card('final','relations-'+arm)
            assert sum(mapped['mapped'].values())==20145
            assert not mapped['graph']['unresolved']and mapped['graph']['fields']==621
            assert mapped['program']==card('final','meta')[arm]
        links=rows(z,'final/relations-combined')
        assert not links['graph']['unresolved']and links['graph']['source']==chosen
        frozen=json.loads(lzma.decompress((A/'v124-build/graph-Codex.json.xz').read_bytes()))
        def checked(g):
            return Counter((owner.split('@')[0],name)for owner,scope in g['code'].items()
                for name,sites in scope['names'].items()for l,c,op in sites if op=='LOAD_FAST_CHECK')
        before,after=map(checked,(frozen,links['graph']))
        assert not before-after and after-before=={('Interview.apply_instruction','eligible'):1}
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
