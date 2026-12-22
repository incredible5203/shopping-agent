"""Verify the frozen source, executable counterfactuals, precise observation changes and the decision."""
from pathlib import Path
import runpy,lzma,sys,json,subprocess,tempfile,zipfile
from hashlib import sha256
from collections import Counter
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=K.parent
F=A.parent
commit='c78e22f370b52412430a55d50d905e45c84e32ea'
pin='5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42'
chosen='4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4'
archive=K/'observations-Codex.zip'
groups=dict(out='next',chosen='finalpick',retest='approved',separate='other')
entry='slice entry orders more edge transfer tariffs validation'.split()
panels='entry orders more edge transfer tariffs validation watch stale resources dispatch expiry timing later isolated mixed-combined caps challenge fresh ceiling wording extra negation separate holdout unseen air conditions cross joint omission retry transition merchants relations-combined'.split()
capture='--capture'in sys.argv
def sha(data):return sha256(data).hexdigest()
def pack(v):return (json.dumps(v,indent=1,sort_keys=True)+'\n').encode()
def install(file,data):
    if capture:(K/file).write_bytes(data)
    assert (K/file).read_bytes()==data,file
def emit(root):
    with zipfile.ZipFile(archive,'w')as z:
        def put(name,b):
            if name in z.NameToInfo:
                assert z.read(name)==b
                return
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_STORED if name.endswith('.xz')else zipfile.ZIP_DEFLATED)
        runpy.run_path(str(K/"history-Codex.py"))["collect"](root,put)
        for group,folder in groups.items():
            put(group+'/meta.json',(root/folder/'meta.json').read_bytes())
            if group!='separate':put(group+'/peer.txt',(root/group/'peer.log').read_bytes())
            for path in sorted((root/group).glob('*-Codex.json')):
                data=path.read_bytes()
                h=json.loads(data)['archive']
                payload=path.with_suffix('.json.xz').read_bytes()
                assert sha(payload)==h
                put('rows/'+h+'.xz',payload)
                put(group+'/'+path.name.removesuffix('-Codex.json')+'.json',data)
def reconstruct(tmp,z):
    for name,args in [('trials',(F/'agent_v123.py',tmp/'next')),('selection',(tmp/'next',tmp/'finalpick')),
                      ('approved',(tmp/'finalpick',tmp/'approved')),('alternatives',(tmp/'next',tmp/'other'))]:
        runpy.run_path(str(K/(name+'-Codex.py')))['build' if name!='alternatives'else'main'](*args)
    for group,folder in groups.items():
        assert (tmp/folder/'meta.json').read_bytes()==z.read(group+'/meta.json')
def rows(z,label):
    report=json.loads(z.read(label+'.json'))
    data=z.read('rows/'+report['archive']+'.xz')
    assert sha(data)==report['archive']
    return json.loads(lzma.decompress(data))
def line(*v):return '\t'.join(str(t).replace('\t',' ').replace('\n',' ')for t in v)
def errors(v):
    if 'errors'in v:return sorted(v['errors'])
    if 'correct'in v:return []if v['correct']else['dispatched'if v.get('dispatched')else'blocked']
    raise ValueError(list(v))
def verify():
    assert sys.version_info[:2]==(3,12)and __debug__ and sys.flags.isolated
    for p in (F/'agent_v123.py',F/'agent_v123.json',A/'v123-build/validation-Codex.json'):
        assert subprocess.check_output(['git','show',commit+':'+str(p)])==p.read_bytes()
    assert sha((F/'agent_v123.py').read_bytes())==pin
    stats=[line('group','panel','arm','n','correct','gains','losses','new_categories','changed','requests','contacts','steps','micro_USD')]
    effects=[line('group','panel','arm','case','original_errors','trial_errors','charge_before','charge_after','request_delta','contact_delta','step_delta')]
    with zipfile.ZipFile(archive)as z:
        assert z.testzip()is None
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:reconstruct(Path(d),z)
        meta={k:json.loads(z.read(k+'/meta.json'))for k in groups}
        selected=meta['retest']['combined']
        assert selected['sha256']==chosen and selected['bytes']==899992
        for group,programs in meta.items():
            assert programs['base']['sha256']==pin
            if group=='separate':continue
            checks=z.read(group+'/peer.txt').decode().splitlines()
            assert checks[0].startswith('artifact '+programs['combined']['sha256'])and checks[-1]=='worst 0'
            assert len(checks)>=201 and all(v.endswith(' 0 0')for v in checks[1:-1])
        reports=[v[:-5]for v in z.namelist()if not v.startswith('history/')and v.endswith('.json')and not v.endswith('/meta.json')]
        assert set(panels)=={v.split('/')[1]for v in reports if v.startswith('retest/')}
        def summary(label):return json.loads(z.read(label+'.json'))
        def score(label,arm):
            x=summary(label)['by'][arm]
            return x.get('all',x)
        for label in sorted(reports):
            group,name=label.split('/')
            r=summary(label)
            assert sha(z.read('rows/'+r['archive']+'.xz'))==r['archive']
            if name.startswith('relations-'):
                assert r['program']==meta[group][name.split('-')[1]]
                assert sum(r['mapped'].values())==20135 and not r['graph']['unresolved']
                continue
            if name.startswith('mixed-'):
                assert r['program']==meta[group][name.split('-')[1]]
                g=r['by']['all']
                assert g['n']==g['correct']==3880 and not g['outcome']
                assert r['digest']==summary('retest/mixed-combined')['digest']
                stats.append(line(group,name,'mixed',3880,3880,0,0,0,g['changed'],'-','-',g['steps'],'-'))
                continue
            if name=='dispatch':
                v=rows(z,label)
                assert v['base']==v['combined']
                for arm,values in r['by'].items():
                    for k,g in values.items():stats.append(line(group,name,arm+'/'+k,g['n'],g['correct'],0,0,0,0,'-','-','-','-'))
                continue
            if name in ('expiry','caps','isolated','stale','watch'):continue
            data=rows(z,label)['rows']
            for arm,delta in data.items():
                root=arm.split('/')[0]+'/base'if '/'in arm else'base'
                base=data[root]
                assert delta.keys()<=base.keys()
                metric=Counter()
                for key,a in base.items():
                    b=delta.get(key,a)
                    x,y=errors(a),errors(b)
                    d=[len(b.get(field,[]))-len(a.get(field,[]))for field in ('prompts','messages','actions')]
                    metric.update(n=1,correct=int(not y),gains=int(bool(x)and not y),losses=int(not x and bool(y)),
                                  new=int(bool(set(y)-set(x))),changed=int(a!=b))
                    if arm!=root and (x or y or a!=b):
                        effects.append(line(group,name,arm,key,','.join(x),','.join(y),a.get('charge','-'),b.get('charge','-'),*d))
                    if group=='retest'and arm.endswith('combined'):
                        if name in entry:
                            assert not b['faults']and b['end']and d[1]<=0 and d[2]<=0
                            assert d[0]<=0 or x==['permission']and not y,(label,key,x,y)
                            assert not b['charge']or b['charge']==503 and list(b['receipt'].values())==[1]
                        else:assert a==b,(label,key)
                    if arm=='share':assert a==b,(label,key)
                g=score(label,arm)
                assert metric['n']==g['n']and metric['correct']==g['correct'],(label,arm,metric,g)
                if group=='retest'and arm.endswith('combined'):assert not metric['losses']and not metric['new']
                stats.append(line(group,name,arm,*(metric[k]for k in ('n','correct','gains','losses','new','changed')),
                    *(g.get(k,'-')for k in ('model','asks','steps','cost_micro'))if name in entry else ('-','-','-','-')))
        for name,(a,b)in dict(entry=(140,192),orders=(220,384),more=(72,480),edge=(48,256),transfer=(32,96),
                              tariffs=(268,320),validation=(144,224)).items():
            label='retest/'+name
            assert score(label,'base')['correct']==a and score(label,'combined')['correct']==b
            assert not score(label,'combined').get('permission')
        assert score('out/slice','pair')['new']==2 and score('out/edge','fast')['lost']==8
        assert score('chosen/transfer','combined')['lost']==6 and score('chosen/transfer','combined')['new']==12
        assert score('separate/merchants','blind')['lost']==4
        assert score('separate/joint','renew')['new']==40 and score('separate/joint','proved')['correct']==260
        assert score('retest/retry','cut')['lost']==28
        assert len(rows(z,'retest/expiry'))==144 and len(rows(z,'retest/isolated'))==11
        assert len(rows(z,'retest/watch'))==24 and summary('retest/stale')['changed']
        assert summary('retest/caps')['states']==252
        assert rows(z,'retest/dispatch')==rows(z,'out/dispatch')
        for n in ('expiry','caps','isolated','stale'):
            assert rows(z,'retest/'+n)==rows(z,'out/'+n)
        install('experiments-Codex.tsv',('\n'.join(stats)+'\n').encode())
        install('effects-Codex.tsv',('\n'.join(effects)+'\n').encode())
        links=runpy.run_path(str(K/'links-Codex.py'))['tables'](rows(z,'retest/relations-combined'),globals())
        files={p.name:sha(p.read_bytes())for p in sorted(K.iterdir())if p.suffix in ('.py','.tsv','.xz')}
        history=runpy.run_path(str(K/'history-Codex.py'))['compare'](z,selected)
        plan=dict(history=history,links=links,commit=commit,control=pin,selected='retest/combined',program=selected,groups=groups,
                  installed=False,reports=len(reports),profiles=len(stats)-1,effects=len(effects)-1,archive=sha(archive.read_bytes()),
                  files=files,bindings=summary('retest/relations-combined')['mapped'])
        install('decision-Codex.json',pack(plan))
        print('Verified',plan['reports'],plan['profiles'],plan['effects'],plan['bindings'],selected)
if __name__=='__main__':
    if capture:emit(Path(sys.argv[1]))
    verify()
