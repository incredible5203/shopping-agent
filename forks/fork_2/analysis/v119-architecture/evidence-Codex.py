"""Pack raw evidence once, check hashes and regenerate human-readable decisions without inference."""
from pathlib import Path
from collections import Counter
import csv, io, json, lzma, sys, hashlib, zipfile, re
K=Path(__file__).resolve().parent
P=K.parent/'v119-plan'
T='local_explicit_pause'
Z=K/'observations-Codex.zip'
base='940d252555b1a8d006c096ba86ba24e77bfa61db6336894da53b67ed5abc70a6'
trial='632a168245f37aa160f11db0cdead1961d0e1e9155629b210b51e2b3aa20994c'
def sha(data):return hashlib.sha256(data).hexdigest()
def pack(root):
    programs=json.loads((root/'lab/meta.json').read_text())
    for name,p in programs.items():
        raw=(root/'lab/arms'/f'{name}.py').read_bytes()
        assert sha(raw)==p['sha256'] and len(raw)==p['bytes']
    assert programs[T]['sha256']==trial
    with zipfile.ZipFile(Z,'w')as z:
        def add(key,raw):
            which=zipfile.ZIP_STORED if key.endswith('.xz')else zipfile.ZIP_DEFLATED
            z.writestr(zipfile.ZipInfo(key),raw,compress_type=which)
        seen=set()
        for folder in ('data','effects','last','test','replay'):
            for path in sorted((root/folder).glob('*-Codex.json')):
                if path.name.startswith('base-visits'):
                    for extra in ('','.xz'):
                        assert Path(str(path)+extra).read_bytes()==(P/(path.name+extra)).read_bytes()
                    continue
                add(folder+'/'+path.name,path.read_bytes())
                doc=json.loads(path.read_bytes())
                if 'archive'in doc:
                    data=Path(str(path)+'.xz').read_bytes()
                    key=sha(data)
                    assert key==doc['archive']
                    if key not in seen:add('rows/'+key+'.json.xz',data)
                    seen.add(key)
        add('programs.json',(root/'lab/meta.json').read_bytes())
    (K/'owners-Codex.tsv').write_bytes((root/'test/owners-Codex.tsv').read_bytes())

def inspect(z,write):
    programs=json.loads(z.read('programs.json'))
    assert programs['base']['sha256']==base==sha((K.parents[1]/'agent_v118.py').read_bytes())
    assert programs[T]==dict(bytes=899315,room=684,sha256=trial)
    if '--source'in sys.argv:
        import runpy
        t=runpy.run_path(str(K/'schedule-Codex.py'))
        build=runpy.run_path(str(P/'trials-Codex.py'))
        joined=dict(build['sources']())['joined']
        assert sha(joined.encode())==programs['joined']['sha256']
        for arm in t['ARMS']:
            text=t['source'](joined,arm.split('_'))
            compile(text,'trial.py','exec')
            assert sha(text.encode())==programs[arm]['sha256'],arm
    docs={k[:-11]:json.loads(z.read(k))for k in z.namelist()if k.endswith('-Codex.json')}
    def read(name):
        key=docs[name]['archive']
        return json.loads(lzma.decompress(z.read('rows/'+key+'.json.xz')))
    seen={d['archive']for d in docs.values()if 'archive'in d}
    for key in seen:assert key==sha(z.read('rows/'+key+'.json.xz'))
    def check(file,rows):
        buf=io.StringIO()
        csv.writer(buf,delimiter='\t',lineterminator='\n').writerows([['-' if v=='' else v for v in r] for r in rows])
        if write:(K/file).write_text(buf.getvalue())
        assert (K/file).read_bytes()==buf.getvalue().encode(),file
    def raw(path):
        data=path.read_bytes()
        assert sha(data)==json.loads(path.with_suffix('').read_text())['archive']
        return json.loads(lzma.decompress(data))
    b=P.parent/'v118-build'
    graph=(b/'graph-Codex.json.xz').read_bytes()
    assert sha(graph)==json.loads((b/'validation-Codex.json').read_text())['files']['graph-Codex.json.xz']
    old=json.loads(lzma.decompress(graph))
    assert old['source']==base
    inv=read('test/inventory')
    def owner(name):
        return re.sub(r'<lambda@\d+,\d+>','<lambda>',name)
    rows=[['field','consumer','trial_line','use','occurrences']]
    for key,sites in sorted(inv['changed_fields'].items()):
        before=Counter((owner(n),inv['mapping'][str(l)],op)for n,l,_,op in old['fields'][key])
        after=Counter((owner(n),l,op)for n,l,_,op in sites)
        assert not before-after
        for (n,l,op),count in sorted((after-before).items()):
            rows.append([key,n,l,op,count])
    assert len({r[0]for r in rows[1:]})==9
    check('access-Codex.tsv',rows)
    frames=docs['test/frames']
    assert frames['counts']==dict(chronological=480,dialogue=384,protected=96,revisions=48,stores=1504)
    changed=read('test/frames')['reordered']
    assert len(changed)==24 and all(not x['dispatched'] and not y['dispatched']for a,b in changed.values()for x,y in zip(a,b)if x!=y)
    original=raw(P/'base-visits-Codex.json.xz')['rows']
    delta=read('test/'+T+'-visits')['rows']
    assert len(original)==3880 and len(delta)==1192 and delta.keys()<=original.keys()
    failures={r['case']:r for r in csv.DictReader((P/'losses-Codex.tsv').open(),delimiter='\t')}
    assert {k for k,v in original.items()if v['errors']}==set(failures)
    ledger=[['case','cause_group','intent','v118_errors','reference_errors','before_charge','after_charge','before_accepted','after_accepted','changed_fields']]
    field=Counter()
    left=Counter()
    for k,a in original.items():
        b=delta.get(k,a)
        assert not set(b['errors'])-set(a['errors']),k
        x,y=a['visit'],b['visit']
        changed=sorted(i for i in x.keys()|y.keys() if x.get(i)!=y.get(i))
        field.update(changed)
        assert x['contacts']==y['contacts']and x['local_inference']==y['local_inference']
        if not a['errors']:continue
        row=failures[k]
        if b['errors']:left[row['group']]+=1
        ledger.append([k,row['group'],row['intent'],','.join(a['errors']),','.join(b['errors']),
          x['result']['charge'],y['result']['charge'],len(x['result']['accepted']),len(y['result']['accepted']),','.join(changed)])
    assert sum(left.values())==248 and field['result']==120
    check('failures-Codex.tsv',ledger)
    boundary=read('data/boundaries')['rows']
    bad=[x for x in boundary if x['expected']!=x['baseline']]
    assert len(boundary)==1288 and len(bad)==43 and all(r['trial']==r['expected'] for r in boundary)
    check('boundaries-Codex.tsv',[['group','input','expected','v118','reference','evidence']]+[
        [r['group'],r['key'],r['expected'],r['baseline'],r['trial'],json.dumps(r['trace'],sort_keys=True)]for r in bad])
    reports=[['suite','arm','n','correct','gains','losses','new_error_cases','bad_pay','bad_edits','misses','prompt_attempts','contacts','changed_prompts']]
    def push(name,arm,v):
        def val(*keys):return next((v[k]for k in keys if k in v),'')
        reports.append([name,arm,v['n'],v['correct'],val('gain','gained'),val('lost'),val('new_error','new'),
         val('charged','payment','charge','permission'),val('unsuitable edit','edit','edits'),val('miss'),
         val('attempts'),val('contacts') if name.endswith(('episodes','challenge'))else '',val('changed_prompts')])
    push('data/visits','base',json.loads((P/'base-visits-Codex.json').read_text())['by']['all'])
    for name,d in sorted(docs.items()):
        group,s=name.split('/')
        if s.endswith(('-visits','-revisions')):
            arm,what=s.rsplit('-',1)
            push(group+'/'+what,arm,d['by']['all']if what=='visits'else d['stats'])
        elif s in ('timing','later','conditions','air','episodes','challenge','ceiling'):
            for arm,v in d['by'].items():push(name,arm,v.get('all',v))
    check('experiments-Codex.tsv',reports)
    def score(name,arm):
        v=docs['test/'+name]['by'][arm]
        return v.get('all',v)['correct']
    for name,arm,want in [('challenge','compiled_'+T,128),('episodes','compiled_'+T,52),('conditions',T,308),('air',T,176),('ceiling','joined',144),('later',T,88),('timing',T,436)]:
        assert score(name,arm)==want
    budgets=docs['test/increase']['by']
    check('increase-Codex.tsv',[['trial','group','n','correct','gain','lost','wrong','blocked','extra_reads','longer_visits']]+[
        [method,group,*[v[k]for k in ('n','correct','gain','lost','wrong','blocked','reads','extra_steps')]]
        for method,grouping in budgets.items() for group,v in grouping.items()])
    assert [budgets[k]['all']['correct'] for k in ('direct0','cart2','product2','both0','both1','both2')]==[30,30,40,30,44,45]
    assert budgets['both2']['all']['reads']==27
    assert [k for k,v in read('test/increase')['rows']['both1'].items()if not v['correct']]==['replace/sparse-good']
    for group in ('approval','constraints'):
        rows=read('replay/'+group)['rows']
        assert rows['base']==rows['selected']
    sellers=read('test/sellers')
    effects={}
    changes=[['case','expected_dispatch','v118','reference','broad_guard','restricted']]
    for k,v in sellers['base']['cases'].items():
        changes.append([k,v['expected']]+[sellers[arm]['cases'][k]['dispatched']for arm in ('base',T,T+'_guard','restricted')])
    check('sellers-Codex.tsv',changes)
    for arm in [T,T+'_guard','restricted']:
        pairs=[(v['correct'],sellers[arm]['cases'][k]['correct'])for k,v in sellers['base']['cases'].items()]
        effects[arm]=[pairs.count((False,True)),pairs.count((True,False))]
    assert list(effects.values())==[[0,0],[3,9],[2,0]]
    screen=read('replay/screen-selected')
    diff=Counter(i for cases in screen.values()for _,a,b in cases.values()for i in a.keys()|b.keys()if a.get(i)!=b.get(i))
    assert diff=={'frames':1504} and docs['test/dialogue']['fields']=={'frames':384}
    assert docs['test/trace-pairs']['turns']=={'base':3510,'selected':3510}
    assert docs['test/inventory']['matched']==46153
    assert docs['test/'+T+'-visits']['digest']=='4c6ba4a0b1c21fa16556ac79212a1bdb183ff65f586c74684414c81eab0d095f'
    data=dict(control=base,reference=trial,release=False,development_arm=T,archive=sha(Z.read_bytes()),summaries=len(docs),unique_archives=len(seen),
              changes=field,remaining=left,seller_gains_losses=effects,screen_fields=diff,
              scripts={p.name:sha(p.read_bytes())for p in sorted(K.glob('*.py'))},owners=sha((K/'owners-Codex.tsv').read_bytes()))
    f=K/'audit-Codex.json'
    if write:f.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    assert json.loads(f.read_text())==data
    print(len(docs),'summaries,',len(seen),'archives,',len(bad),'boundary failures, remaining',left,'changed',field)

if __name__=='__main__':
    args=sys.argv[1:]
    if args and args[0]=='--collect':pack(Path(args[1]))
    with zipfile.ZipFile(Z)as z:
        if args and args[0]=='--read':
            summary=z.read(args[1]+'-Codex.json')
            if '--rows'in args:
                key=json.loads(summary)['archive']
                sys.stdout.buffer.write(lzma.decompress(z.read('rows/'+key+'.json.xz')))
            else:sys.stdout.buffer.write(summary)
        else:inspect(z,bool(args and args[0]=='--collect'))
