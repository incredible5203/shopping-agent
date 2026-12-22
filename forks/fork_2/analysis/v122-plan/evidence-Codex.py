"""Pin the evaluation freeze and verify the evidence used to select the next trial. Run from private/oro."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys,tempfile,runpy,zipfile,subprocess
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
J=K.parent/'v121-build'
P=K.parent/'v121-plan'
F=K.parents[1]
frozen=F/'agent_v121.py'
commit='777c1d89b3b1dd161fe5d28994da492666af1ad9'
pin='091ab1a6429f1547193fc89ce71410ae1324acb3e44bee43b8fde90cef96a4fd'
chosen='26f6990315c1551e40eea21318cd9c6626b5d811db8e6956074b8ed0d8b33ef3'
archive=K/'observations-Codex.zip'
decision=K/'decision-Codex.json'
folders=['out','scoped','limit']
panels=['conditions','air','joint','omission','cross','challenge','wording']
def sha(b):return sha256(b).hexdigest()
def pack(v):return (json.dumps(v,indent=1,sort_keys=True)+'\n').encode()
def save(root):
    assert (root/'next/arms/base.py').read_bytes()==frozen.read_bytes()
    with zipfile.ZipFile(archive,'w')as z:
        def put(name,b):
            if name in z.namelist():assert z.read(name)==b
            else:z.writestr(zipfile.ZipInfo(name),b)
        put('programs.json',(root/'next/meta.json').read_bytes())
        for part in folders:
            d=root/part
            for file in sorted(d.glob('*-Codex.json')):
                name=file.name.removesuffix('-Codex.json')
                card=json.loads(file.read_bytes())
                raw=file.with_suffix('.json.xz').read_bytes()
                assert sha(raw)==card['archive']
                if name.startswith('relations-') and name!='relations-combined':
                    # Keep every before/after binding and the graph digest. Regenerate intermediate graphs on demand.
                    v=json.loads(lzma.decompress(raw))
                    raw=lzma.compress(pack({k:v[k]for k in ('origin','added','source_lines')}),preset=2)
                    card['original_archive']=card['archive']
                    card['archive']=sha(raw)
                put(part+'/'+name+'.json',pack(card))
                put('rows/'+card['archive']+'.xz',raw)
            for n in panels[:5]:
                if part=='out'and n=='cross':continue
                log=(d/(n+'.log')).read_text().splitlines()[-1]
                assert log.startswith('reverse exact '+n)
                put(part+'/'+n+'.order',log.encode())
def card(z,name):return json.loads(z.read(name+'.json'))
def raw(z,name):
    key=card(z,name)['archive']
    b=z.read('rows/'+key+'.xz')
    assert sha(b)==key
    return json.loads(lzma.decompress(b))
def verify():
    assert sha(frozen.read_bytes())==pin and frozen.read_bytes()==subprocess.check_output(['git','show',commit+':'+str(frozen)])
    b=json.loads((J/'validation-Codex.json').read_text())
    assert b['program']['sha256']==pin
    for name,key in b['files'].items():assert sha((J/name).read_bytes())==key
    for name in ('remaining-Codex.tsv','materials-Codex.tsv','observations-Codex.zip'):
        assert (P/name).read_bytes()==subprocess.check_output(['git','show',commit+':'+str(P/name)])
    failures=['panel\tcase\tmode\tending\tdetail\tbefore\tafter\tchange\tedits_before\tedits_after\tcharge_before\tcharge_after\tasks_before\tasks_after\tsteps_before\tsteps_after']
    table=['panel\tarm\tcases\tcorrect\tgains\tlost\tnew_errors\timproper_edits\timproper_payments\tmisses']
    def write(name,s):
        f=K/(name+'-Codex.tsv')
        b=('\n'.join(s)+'\n').encode()
        if '--capture'in sys.argv:f.write_bytes(b)
        assert f.read_bytes()==b
    with zipfile.ZipFile(archive)as z:
        meta=card(z,'programs')
        assert meta['base']==b['program']and meta['combined']==dict(sha256=chosen,bytes=899974,room=25)
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:
                q=Path(d)
                runpy.run_path(str(K/'trials-Codex.py'))['build'](frozen,q)
                for n in ('bounded','authority'):runpy.run_path(str(K/(n+'-Codex.py')))['build'](q)
                assert json.loads((q/'meta.json').read_bytes())==meta
        names=sorted(i[:-5]for i in z.namelist()if i.endswith('.json')and i!='programs.json')
        maps=set()
        for name in names:
            report=card(z,name)
            h=report['archive']
            assert sha(z.read('rows/'+h+'.xz'))==h
            for key,info in report.get('programs',{}).items():assert info==meta[key]
            if '/relations-'in name:
                arm=name.split('relations-')[1]
                maps.add(arm)
                assert report['graph']['source']==meta[arm]['sha256'] and not report['graph']['unresolved']
                assert sum(report['mapped'].values())==20128
                d=raw(z,name)
                assert sum(map(len,d['origin'].values()))==20128
                if arm=='combined':
                    assert set(d['graph']['code'])==set(d['flow'])
                    assert len(d['fields'])==621
            if '/mixed-'in name:
                assert report['by']['all']['correct']==3880 and not raw(z,name)
            if name.split('/')[-1]in panels[:5]:
                assert z.read(name+'.order').startswith(b'reverse exact ')
        assert maps==set(meta)-{'base'}
        isolated=raw(z,'limit/isolated')
        assert len(isolated)==11 and sum(v['n']for v in isolated.values())==3880
        with zipfile.ZipFile(P/'observations-Codex.zip')as original:
            assert isolated==json.loads(original.read('bounded/isolated.json'))['selected']
        dispatch=raw(z,'limit/dispatch')
        assert dispatch['base']==dispatch['combined']
        for n in panels:
            refs=[]
            for part in folders:
                name=part+'/'+n
                if name not in names:continue
                r=raw(z,name)
                by=card(z,name)['by']
                base=r['rows']['base']
                refs.append((r['inputs'],base))
                assert refs[0]==refs[-1]
                for arm,values in by.items():
                    all_=values['all']
                    data=base|r['rows'][arm]
                    totals=Counter(n=len(data))
                    for key,v in data.items():
                        before=base[key]
                        a=set(before['errors']);b1=set(v['errors'])
                        totals.update(correct=int(not b1),gain=int(bool(a)and not b1),lost=int(not a and bool(b1)),new=int(bool(b1-a)))
                        totals.update(b1)
                        if arm in ('factor','share'):assert v==before
                        if arm=='combined':
                            c=r['inputs'][key]
                            x,y=before['visit'],v['visit']
                            assert y['result']['end']and y['effort']['steps']<=c['cap']
                            assert y['contacts']==x['contacts']
                            if a or b1:
                                seq=[n,key,c['mode'],c['ending'],c['detail'],','.join(sorted(a))or'-',','.join(sorted(b1))or'-',
                                     'recovered'if not b1 else'remaining']
                                for fn in (lambda w:len(w['result']['accepted']),lambda w:w['result']['charge'],
                                           lambda w:len(w['contacts']),lambda w:w['effort']['steps']):seq+=[fn(x),fn(y)]
                                failures.append('\t'.join(map(str,seq)))
                    for key in ('n','correct','lost','new','edit','payment','miss'):
                        assert totals[key]==all_.get(key,0),(name,arm,key)
                    if arm=='combined':assert totals['lost']==totals['new']==0
                    table.append('\t'.join(map(str,[name,arm]+[totals[k]for k in ('n','correct','gain','lost','new','edit','payment','miss')])))
        for part in folders:
            t=raw(z,part+'/transition')['rows']
            assert all(v==t['base']for v in t.values())
        a=card(z,'out/merchants')['by']
        assert a['joined']['all']['lost']==10 and a['read']['all']['lost']==11
        a=card(z,'limit/merchants')['by']
        assert a['combined']['all']['lost']==0 and a['combined']['all']['correct']==57
        d=card(z,'limit/retry')['by']
        assert d['combined']['all']['correct']==104 and d['cut']['all']['lost']==28
        costs=card(z,'limit/resources')
        assert costs['paths']>=52
        for mode in ('direct','account','expensive'):
            a=costs['by'][mode+'/combined']['all']
            assert a['n']==232 and a['lost']==a['new']==a['more_contacts']==a['more_steps']==0
            assert costs['by'][mode+'/factor']['all']['changed']==0
        assert costs['by']['direct/combined']['all']['correct']==206
        bills=raw(z,'limit/resources')
        assert len(bills['flow'])==56
        for mode in ('direct','account','expensive'):
            a,b1=[bills['rows'][mode+'/'+arm] for arm in ('base','combined')]
            for key,prior in a.items():
                after=b1[key]
                assert after['end']and not after['faults']
                assert len(after['prompts'])-len(prior['prompts'])<=5
                if len(after['prompts'])>len(prior['prompts']):
                    assert prior['errors']==['unsuitable edit']and not after['errors']
                if mode!='direct':
                    price=after['account']
                    assert price['charged']<=price['cap']and price['invocations']<=price['limit']
                    assert round(price['charged']-prior['account']['charged'],8)<=0.00075
        write('effects',failures)
        write('experiments',table)
    files={p.name:sha(p.read_bytes())for p in K.iterdir()if p.suffix in ('.py','.tsv')}
    record=dict(frozen=commit,control=meta['base'],proposal=meta['combined'],program='combined',reports=names,
                files=files,archive=sha(archive.read_bytes()),status='design only',inventory=sha((J/'validation-Codex.json').read_bytes()))
    if '--capture'in sys.argv:decision.write_bytes(pack(record))
    assert json.loads(decision.read_bytes())==record
    print(len(names),'reports,',len(failures)-1,'case comparisons,',record['proposal'])
if __name__=='__main__':
    if '--read'in sys.argv:
        with zipfile.ZipFile(archive)as z:
            fn=raw if '--rows'in sys.argv else card
            print(pack(fn(z,sys.argv[sys.argv.index('--read')+1])).decode())
    else:
        if '--capture'in sys.argv:save(Path(sys.argv[sys.argv.index('--capture')+1]))
        verify()
