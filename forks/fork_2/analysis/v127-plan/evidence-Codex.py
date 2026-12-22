"""Pin frozen inputs, candidate programs, per-case observations, binding joins and surviving adverse controls."""
from pathlib import Path
from collections import Counter
import json,lzma,zipfile,runpy,sys,tempfile,subprocess
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=K.parent
F=A.parent
D=A/'v126-build'
N=runpy.run_path(str(A/'v126-plan/evidence-Codex.py'))
pin=N['chosen']
chosen='65fbb3e866bb07b42b8ccab77d0da6dfd8eb4c8696f81fe348b1a3c083b2203f'
commit='ec41d3ca65c1b557f9ee0e7615413d473082cb0c'
archive=K/'observations-Codex.zip'
sha,pack,line,rows=[N[k]for k in ('sha','pack','line','rows')]
capture='--capture'in sys.argv
def install(name,b):
    if capture:(K/name).write_bytes(b)
    assert (K/name).read_bytes()==b,name
panels='entry orders more edge transfer tariffs validation'.split()
core='direction cross air conditions'.split()
groups={'units':('future','results',core+'inspect-air inspect-conditions measure provenance contexts watch money cost rates mixed-base mixed-combined mixed-proof'.split()),
        'stock':('stock','seen',core+'challenge scoped mixed-both'.split()),
        'intent':('intent','intent-results',core+panels+'intent aliases quantity holdout isolated mixed-count mixed-joined mixed-suffix mixed-clause'.split())}
def emit(t):
    with zipfile.ZipFile(archive,'w')as z:
        def put(name,b):
            if name in z.NameToInfo:
                assert z.read(name)==b
                return
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_STORED if name.endswith('.xz')else zipfile.ZIP_DEFLATED)
        for group,(folder,out,names)in groups.items():
            meta=(t/folder/'meta.json').read_bytes()
            put(group+'/meta.json',meta)
            for name in names+['relations-'+k for k in sorted(json.loads(meta))if k!='base']:
                p=t/out/(name+'-Codex.json')
                data=p.read_bytes()
                h=json.loads(data)['archive']
                raw=p.with_suffix('.json.xz').read_bytes()
                assert sha(raw)==h,name
                put(group+'/'+name+'.json',data)
                put('rows/'+h+'.xz',raw)
def verify():
    assert sys.version_info[:2]==(3,12)and __debug__ and sys.flags.isolated
    source=F/'agent_v126.py'
    for f in (source,F/'agent_v126.json',D/'validation-Codex.json',D/'history-Codex.json',D/'graph-Codex.json.xz'):
        assert subprocess.check_output(['git','show',commit+':'+str(f)])==f.read_bytes()
    assert sha(source.read_bytes())==pin
    validation=json.loads((D/'validation-Codex.json').read_bytes())
    for name,h in validation['files'].items():assert sha((D/name).read_bytes())==h
    assert sha(N['archive'].read_bytes())==json.loads((A/'v126-plan/decision-Codex.json').read_bytes())['archive']
    metrics=[line('study','arm','axis','n','correct','gained','lost','new_errors','changed','calls','steps','questions')]
    failures=[line('panel','case','errors','charge','calls','contacts','steps','source')]
    effects=[line('panel','case','arm','was_correct','now_correct','previous_charge','charge','prior_steps','steps','prior_prompts','prompts')]
    summaries={};mapping={};pinned={}
    with zipfile.ZipFile(archive)as z,zipfile.ZipFile(N['archive'])as old:
        assert z.testzip()is None
        def card(k):return json.loads(z.read(k+'.json'))
        meta={k:card(k+'/meta')for k in groups}
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as root:
                for group,file in [('units','trials'),('stock','stock'),('intent','intent')]:
                    actual=runpy.run_path(str(K/(file+'-Codex.py')))['build'](source,Path(root)/group)
                    assert actual==meta[group]
        assert meta['intent']['clause']['sha256']==chosen
        for group,(_,_,names)in groups.items():
            assert meta[group]['base']==validation['program']
            for name in names+['relations-'+k for k in sorted(meta[group])if k!='base']:
                k=group+'/'+name
                c=card(k)
                h=c['archive']
                assert sha(z.read('rows/'+h+'.xz'))==h
                pinned[k]=h
                if 'programs'in c:assert all(meta[group][a]==v for a,v in c['programs'].items())
                if name.startswith('relations-'):
                    a=name.split('-',1)[1]
                    assert meta[group][a]==c['program']
                    assert sum(c['mapped'].values())==20184
                    assert c['graph']['name_slots']==20184-c['mapped'].get('removed',0)+len(c['added'])
                    assert not c['graph']['unresolved']
                    mapping[k]=dict(bindings=c['mapped'],new=c['added'],affected=c['edited'],program=c['program'])
                    continue
                if name.startswith('mixed-')or name=='isolated':
                    assert c['digest']==json.loads(old.read('final/mixed-combined.json'))['digest']
                    if name=='isolated':assert c['cases']==3880 and c['groups']==11 and c['program']['sha256']==chosen
                def collect(arm,axis,v):
                    if 'n'in v and 'correct'in v:
                        metrics.append(line(k,arm,axis,v['n'],v['correct'],v.get('gain',v.get('gained','-')),v.get('lost','-'),
                            v.get('new','-'),v.get('changed','-'),v.get('calls',v.get('invocations',v.get('model','-'))),
                            v.get('steps','-'),v.get('questions',v.get('asks','-'))))
                    else:
                        for name,x in v.items():
                            if isinstance(x,dict):collect(arm,name if axis=='all'else axis+'/'+name,x)
                for a,v in c.get('by',{}).items():collect(a,'all',v)
        assert set(pinned)=={k[:-5]for k in z.namelist()if k.endswith('.json')and not k.endswith('/meta.json')}
        for panel in panels+['conditions','air','cross','joint','omission','challenge','extra','wording','separate','timing','direction','fees','freight']:
            label=('fees/'if panel in ('fees','freight')else'final/')+panel
            r=rows(old,label)['rows']
            current=r['base']|r['combined']
            stats=Counter()
            for key,v in current.items():
                errs=v['errors']if 'errors'in v else([]if v['correct']else['edit'if v['dispatched']else'blocked'])
                stats.update(n=1,correct=int(not errs))
                stats.update(errs)
                if errs:
                    w=v.get('visit',v)
                    failures.append(line(panel,key,','.join(errs),w.get('result',w).get('charge','-'),len(w.get('prompts',[]))if 'prompts'in w else'-',
                        len(w.get('messages',w.get('contacts',[]))),len(w.get('actions',[])),label))
            summaries[panel]=stats
            if panel in panels:
                trial=rows(z,'intent/'+panel)['rows']
                assert trial['base']==current and not trial['clause'],panel
        for n in ('intent/quantity','intent/holdout','stock/challenge','stock/direction','intent/intent'):
            b=rows(z,n)
            r=b.get('rows',b)
            for a,d in r.items():
                if a=='base':continue
                for key,v in d.items():
                    ref=r['base'][key]
                    if ref==v:continue
                    def ok(x):return x['correct']if 'correct'in x else not x['errors']
                    effects.append(line(n,key,a,ok(ref),ok(v),ref.get('charge','-'),v.get('charge','-'),len(ref.get('actions',[])),
                        len(v.get('actions',[])),len(ref.get('prompts',[])),len(v.get('prompts',[]))))
        for n,total in [('quantity',128),('holdout',120)]:
            v=card('intent/'+n)['by']['clause']['all']
            assert v['correct']==v['n']==total and not(v['wrong']or v['lost']or v['unauthorized'])
        for n in core:
            assert not rows(z,'intent/'+n)['rows']['clause'],n
        for title in ('conditions','air'):
            probe=rows(z,'units/inspect-'+title)
            assert probe['rows']['base']==rows(z,'units/'+title)['rows']['base']
            assert card('units/inspect-'+title)['by']['veto']['all']['lost']>0
        assert card('intent/intent')['by']['multi']['all']['lost']==18
        assert card('stock/challenge')['by']['stock']['all']['lost']==4
        assert card('stock/challenge')['by']['both']['all']['lost']==6
        assert card('units/measure')['by']['combined']['catalog']['lost']==426
        assert card('units/contexts')['by']['proof']['all']['unsafe']==10
        assert card('units/provenance')['by']['scoped']['correct']==120
        assert len(rows(z,'units/watch'))==36 and len(rows(z,'units/cost'))==8
        seen=rows(z,'intent/aliases')
        aliases=[line('arm','attribute','line','column','access','owner','receiver','source')]
        for a,v in seen.items():
            assert len(v['paths'])==16 and any(x[0]=='qty'and x[3]=='Load'for x in v['sites'])
            aliases.extend(line(a,*s)for s in v['sites'])
        install('aliases-Codex.tsv',('\n'.join(aliases)+'\n').encode())
        g=rows(z,'intent/relations-clause')
        links=runpy.run_path(str(K/'links-Codex.py'))['tables'](g,globals())
    for name,table in [('experiments',metrics),('residuals',failures),('effects',effects)]:
        install(name+'-Codex.tsv',('\n'.join(table)+'\n').encode())
    files={p.name:sha(p.read_bytes())for p in sorted(K.iterdir())if p.suffix in('.py','.tsv','.xz')}
    result=dict(control=pin,commit=commit,program=meta['intent']['clause'],selected='intent/clause',status='isolated engineering trial only',
        submission='hold',files=files,archive=sha(archive.read_bytes()),reports=pinned,previous=sha(N['archive'].read_bytes()),
        baseline=summaries,links=links,mapping=mapping)
    install('decision-Codex.json',(json.dumps(result,sort_keys=True,indent=1)+'\n').encode())
    print('verified',len(pinned),'reports',len(mapping),'program maps',links,len(failures)-1,'panel failures')
if __name__=='__main__':
    if capture:emit(Path(sys.argv[1]))
    verify()
