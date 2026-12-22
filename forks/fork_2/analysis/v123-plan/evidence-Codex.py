"""Verify the frozen sources, trial reconstructions, archived observations and decision tables from private/oro."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,zipfile,runpy,tempfile,subprocess,sys
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
J=K.parent/'v122-build'
F=K.parents[1]
frozen=F/'agent_v122.py'
commit='2e37a521fb2cda8ee49f7f84436575ea3936be62'
pin='0db5081d4582d288d7199536aac25480148f7f64f59baf16e2337360092ad4a2'
chosen='5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42'
folders={'out':'next','scoped':'next','separate':'next','checked':'proposed','retest':'proposed',
         'probes':'alternatives','proved':'alternatives','order':'ordered','corrected':'ordered','choice':'pick','last':'pick'}
archive=K/'observations-Codex.zip'
capture='--capture'in sys.argv
def sha(b):return sha256(b).hexdigest()
def pack(v):return (json.dumps(v,indent=1,sort_keys=True)+'\n').encode()
def write(name,b):
    p=K/(name+'-Codex'+('.json'if isinstance(b,dict)else'.tsv'))
    data=pack(b)if isinstance(b,dict)else ('\n'.join(b)+'\n').encode()
    if capture:p.write_bytes(data)
    assert p.read_bytes()==data,name
def prepare(d):
    def build(name,*args):
        runpy.run_path(str(K/(name+'-Codex.py')))['build'](*args)
    build('trials',frozen,d/'next')
    for s in ('scopes','second'):build(s,d/'next')
    build('selected',d/'next',d/'proposed')
    for s,target in [('diagnostics','alternatives'),('order','ordered'),('choice','pick')]:
        build(s,d/'proposed',d/target)
    build('proof',d/'alternatives')
def save(d):
    with zipfile.ZipFile(archive,'w')as z:
        def put(name,b):
            if name in z.namelist():assert z.read(name)==b
            else:z.writestr(zipfile.ZipInfo(name),b)
        for group in sorted(set(folders.values())):
            put('programs/'+group+'.json',(d/group/'meta.json').read_bytes())
        put('comparison.txt',(d/'choice/team.txt').read_bytes())
        for part in folders:
            for file in sorted((d/part).glob('*-Codex.json')):
                name=file.name.removesuffix('-Codex.json')
                if (part,name)==('order','orders'):continue
                doc=json.loads(file.read_bytes())
                raw=file.with_suffix('.json.xz').read_bytes()
                assert sha(raw)==doc['archive']
                if name.startswith('relations-') and (part,name)!=('choice','relations-combined'):
                    v=json.loads(lzma.decompress(raw))
                    raw=lzma.compress(pack({k:v[k]for k in ('origin','added','source_lines')}),preset=2)
                    doc['original_archive']=doc['archive']
                    doc['archive']=sha(raw)
                put(part+'/'+name+'.json',pack(doc))
                put('rows/'+doc['archive']+'.xz',raw)
                log=file.parent/(name+'.log')
                if log.exists():
                    lines=[s for s in log.read_text().splitlines()if s.startswith('reverse exact '+name)]
                    if lines:put(part+'/'+name+'.order',lines[-1].encode())
def card(z,n):return json.loads(z.read(n+'.json'))
def raw(z,n):
    h=card(z,n)['archive']
    b=z.read('rows/'+h+'.xz')
    assert sha(b)==h
    return json.loads(lzma.decompress(b))
def checks(d):
    return Counter((k.split('@')[0],n)for k,v in d['code'].items()for n,w in v['names'].items()for l,c,op in w if op=='LOAD_FAST_CHECK')
def errors(v):
    if 'errors'in v:return sorted(v['errors'])
    return []if v['correct']else ['dispatched'if v.get('dispatched')else'blocked']
def facts(v):
    r=v.get('visit',v)
    val=r.get('result',r)
    return [val.get('charge','-'),len(r.get('actions',[])),len(r.get('contacts',r.get('messages',[]))),
            len(r.get('prompts',[]))if 'prompts'in r else r.get('effort',{}).get('models','-'),r.get('account',{}).get('charged','-')]
def line(*v):return '\t'.join(str(x).replace('\t',' ').replace('\n',' ')for x in v)
def verify():
    assert sha(frozen.read_bytes())==pin and frozen.read_bytes()==subprocess.check_output(['git','show',commit+':'+str(frozen)])
    b=json.loads((J/'validation-Codex.json').read_text())
    assert b['program']['sha256']==pin
    for name,key in b['files'].items():assert sha((J/name).read_bytes())==key
    table=['panel\tarm\tcases\tcorrect\tgains\tlost\tnew_errors\timproper_edits\timproper_payments\tmisses\tchanged\tmodel_requests\tcontacts\tsteps\tmicro_usd']
    effects=['panel\tarm\tcase\tbefore\tafter\tchange\tcharge0\tsteps0\tcontacts0\tmodel0\tusd0\tcharge1\tsteps1\tcontacts1\tmodel1\tusd1']
    with zipfile.ZipFile(archive)as z:
        groups={n:card(z,'programs/'+n)for n in sorted(set(folders.values()))}
        for m in groups.values():assert m['base']==b['program']
        assert groups['pick']['combined']==dict(sha256=chosen,bytes=899931,room=68)
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:
                prepare(Path(d))
                for n,m in groups.items():assert json.loads((Path(d)/n/'meta.json').read_bytes())==m,n
        comparison=z.read('comparison.txt').decode().splitlines()
        assert chosen in comparison[0] and comparison[-1]=='worst 0'
        names=sorted(i[:-5]for i in z.namelist()if i.endswith('.json')and not i.startswith('programs/'))
        maps=set()
        for name in names:
            part,panel=name.split('/')
            meta=groups[folders[part]]
            c=card(z,name)
            h=c['archive']
            assert sha(z.read('rows/'+h+'.xz'))==h
            for key,info in c.get('programs',{}).items():assert info==meta[key],(name,key)
            if panel.startswith('relations-'):
                arm=panel[10:]
                maps.add((folders[part],arm))
                assert c['graph']['source']==meta[arm]['sha256']and not c['graph']['unresolved']
                m=raw(z,name)
                assert sum(c['mapped'].values())==sum(map(len,m['origin'].values()))==20135
                if name=='choice/relations-combined':
                    old=json.loads(lzma.decompress((J/'graph-Codex.json.xz').read_bytes()))
                    left,right=checks(old),checks(m['graph'])
                    assert not left-right and right-left==Counter({('Interview.apply_instruction','eligible'):1,('Interview.apply_instruction','doubt'):2})
                    assert old['fields'].keys()==m['graph']['fields'].keys()
                continue
            by=c.get('by',{})
            if panel.startswith('mixed-'):by={panel[6:]:by}
            for arm,groups_ in sorted(by.items()):
                if panel=='dispatch':pairs=[(arm+'/'+k,v)for k,v in sorted(groups_.items())]
                elif 'n'in groups_ and 'correct'in groups_:pairs=[(arm,groups_)]
                elif 'all'in groups_:pairs=[(arm,groups_['all'])]
                else:continue
                for a,v in pairs:
                    table.append(line(name,a,v['n'],v['correct'],v.get('gain',v.get('gained',0)),v.get('lost',0),
                        v.get('new',v.get('new_error',0)),v.get('edit',v.get('unsuitable edit',v.get('wrong',0))),
                        v.get('payment',v.get('permission',0)),v.get('miss',0),v.get('changed','-'),
                        v.get('calls',v.get('model','-'))if panel in ('entry','tariffs','orders','resources','validation')else'-',
                        v.get('asks',v.get('contacts','-'))if panel in ('entry','tariffs','orders','resources','validation')else'-',
                        v.get('steps','-')if panel in ('entry','tariffs','orders','resources','validation')else'-',v.get('micro','-')))
            if not (part in ('choice','last','probes','proved','corrected','separate','out','scoped')or name=='order/validation'):continue
            if 'base'not in by and panel!='resources':continue
            if panel=='dispatch':continue
            rows=raw(z,name).get('rows',{})
            for arm,vs in rows.items():
                root=arm.rsplit('/',1)[0]+'/base'if '/'in arm else'base'
                if arm==root or arm=='cut':continue
                gain=lost=0
                for key,v in rows[root].items():
                    w=vs.get(key,v)
                    x,y=errors(v),errors(w)
                    if part in ('choice','last'):
                        assert not set(y)-set(x),(name,arm,key,x,y)
                        if arm=='share':assert w==v,(name,key)
                    if not x and not y and w==v:continue
                    gain+=bool(x)and not y
                    lost+=not x and bool(y)
                    status='gain'if x and not y else'lost'if y and not x else'changed'if w!=v else'remains'
                    if (part in ('choice','last')and arm!='share')or w!=v:
                        effects.append(line(name,arm,key,','.join(x)or'ok',','.join(y)or'ok',status,*facts(v),*facts(w)))
                v=by[arm].get('all',by[arm])
                assert v.get('lost',lost)==lost and v.get('gained',v.get('gain',gain))==gain,(name,arm,gain,lost)
        assert maps=={(g,n)for g,m in groups.items()for n in m if n!='base'},maps
        def score(key,arm='combined'):
            v=card(z,key)['by'][arm]
            return v.get('all',v)
        for key,correct in dict(wording=108,holdout=288,fresh=384,ceiling=192,challenge=364,extra=300,entry=140,
            orders=220,tariffs=268,validation=144,conditions=384,air=286,cross=288,joint=220,omission=152,merchants=57,
            retry=104,transition=192,timing=488,later=112,unseen=240,negation=96).items():
            v=score('choice/'+key)
            assert v['correct']==correct and not v.get('lost') and not v.get('new'),(key,v)
        assert score('last/fresh')['correct']==164 and score('last/fresh')['payment']==124
        assert score('choice/resources','direct/combined')['correct']==206 and score('choice/resources','expensive/combined')['correct']==172
        assert score('choice/tariffs')['micro']==2716200 and score('choice/tariffs')['more']==12
        assert score('probes/joint','renew')['payment']==40 and score('probes/merchants','blind')['lost']==4
        assert score('separate/fresh','release')['lost']==56 and score('corrected/orders')['new']==8
        assert card(z,'choice/isolated')['cases']==3880 and card(z,'choice/caps')['states']==252
        assert card(z,'choice/mixed-combined')['by']['all']['correct']==3880
        assert card(z,'choice/mixed-share')['by']['all']['changed']==0
        assert len(raw(z,'choice/entry')['paths'])==384
        for n,count,delta in [('entry',12,21),('orders',20,21),('tariffs',12,11),('validation',0,0)]:
            v=raw(z,'choice/'+n)['rows']
            changed=[(v['base'][k],w)for k,w in v['combined'].items()if v['base'][k]!=w]
            assert len(changed)==count
            for old,new in changed:
                assert old['errors']==['permission'] and not new['errors']and old['charge']==503 and new['charge']==0
                assert old['messages']==new['messages']and len(old['actions'])==len(new['actions'])
                assert len(new['prompts'])-len(old['prompts'])==delta
                if n=='tariffs':assert round(1e6*(new['account']['charged']-old['account']['charged']))==1650
        data=raw(z,'choice/dispatch')
        assert data['base']==data['combined']and len(data['base']['boundaries'])==1288
        assert sum(v['baseline']!=v['expected']for v in data['base']['boundaries'])==39
        assert all(v['trial']==v['expected']for v in data['base']['boundaries'])
        assert all(v['paid']==0 for k,v in card(z,'choice/expiry')['by'].items()if k!='unaltered')
        for n in ('air','cross','conditions','joint','omission'):assert 'choice/'+n+'.order'in z.namelist(),n
        write('experiments',table)
        write('effects',effects)
        summary=dict(control=pin,commit=commit,program=groups['pick']['combined'],selected='pick/combined',installed=False,
                     archive=sha(archive.read_bytes()),reports=len(names),bindings=card(z,'choice/relations-combined')['mapped'],
                     trials=len(maps),comparisons=len(comparison)-2,groups=folders,panels=len(table)-1,effects=len(effects)-1,
                     files={p.name:sha(p.read_bytes())for p in sorted(K.iterdir())if p.suffix in ('.py','.tsv','.md')})
        write('decision',summary)
        print('Verified',len(names),'reports,',len(maps),'trial maps,',len(effects)-1,'case rows and',chosen)
if __name__=='__main__':
    if capture:save(Path(sys.argv[sys.argv.index('--capture')+1]))
    verify()
