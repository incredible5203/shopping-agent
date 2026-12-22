"""Recompute paired outcomes from frozen, selected and rejected visits. Archive original reports and deduplicated deltas."""
from pathlib import Path
from collections import Counter
import csv,io,json,lzma,sys,runpy,zipfile,tempfile
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'replay-Codex.py'))
sha,pack=R['sha'],R['pack']
archive=J/'observations-Codex.zip'
stages=dict(first=('replay','score','trials'),second=('candidate','test','revised'),
            broad=('final','proof','decision'),kept=('kept','verified','selected'),stamp=('stamp','cart','cart'),
            guarded=('safe','cross','protected'),bounded=('bounded','audit','bounded'))
def collect(root):
    data={}
    for name,(q,out,script)in stages.items():
        d=root/out
        for folder in (d,root/q):
            for p in sorted(folder.glob('*-Codex.json')):
                key=name+'/'+p.stem[:-6]+'.json'
                assert key not in data
                data[key]=p.read_bytes()
                report=json.loads(data[key])
                if 'archive'in report:
                    b=p.with_suffix('.json.xz').read_bytes()
                    assert sha(b)==report['archive']
                    data['rows/'+sha(b)+'.xz']=b
        data[name+'/meta.json']=(root/q/'meta.json').read_bytes()
        if name=='broad':
            failures={n:(d/(n+'.log')).read_text().splitlines()[-1] for n in ('screen','products')}
            assert all(s.startswith('AssertionError')for s in failures.values())
            data['broad/rejections.json']=pack(failures)
        if name=='kept':
            assert (d/'conditions.log').read_text().count('reverse exact')==2
            for ext in ('.json','.json.xz'):
                k='visits-selected-Codex'+ext
                assert (root/'repeat120'/k).read_bytes()==(d/k).read_bytes()
            for n in 'accounting approval conditions constraints controls dialogue entry extra full holdout increases isolated map merchant negation price products revisions screen timing trace visits'.split():
                assert (d/(n+'.done')).read_text().strip()=='ok'
        if name=='bounded':
            for n in 'accounting approval conditions constraints dialogue entry expiry extra full holdout increases isolated joint map merchant negation price products revisions screen timing trace visits'.split():
                assert (d/(n+'.done')).read_text().strip()=='ok'
            for n in ('joint','omission','conditions'):
                assert 'reverse exact'in(d/(n+'.log')).read_text()
    with zipfile.ZipFile(archive,'w')as writer:
        for k,b in sorted(data.items()):
            typ=zipfile.ZIP_STORED if k.endswith('.xz')else zipfile.ZIP_DEFLATED
            writer.writestr(zipfile.ZipInfo(k,date_time=(2026,12,22,0,0,0)),b,compress_type=typ)
def doc(k):return json.loads(z.read(k+'.json'))
def raw(k):
    h=doc(k)['archive']
    b=z.read('rows/'+h+'.xz')
    assert sha(b)==h
    return json.loads(lzma.decompress(b))
def table(name,rows):
    s=io.StringIO()
    csv.writer(s,delimiter='\t',lineterminator='\n').writerows(rows)
    p=J/(name+'-Codex.tsv')
    if '--collect'in sys.argv:p.write_text(s.getvalue())
    assert p.read_text()==s.getvalue()
def ledger():
    base=R['prior']('base-visits')
    a=base['rows']|R['prior']('selected-visits')['rows']
    assert len(a)==3880 and not raw('first/visits-split') and not raw('first/visits-base')
    b=a|raw('bounded/visits-selected')
    for arm,rows in [('base',a),('selected',b)]:
        assert sha(pack(rows))==doc(('first'if arm=='base'else'bounded')+'/visits-'+arm)['digest']
        for n,d in doc('bounded/isolated')[arm].items():
            subset={k:v for k,v in rows.items()if k.startswith(n+'/')}
            assert d==dict(n=len(subset),digest=sha(pack(subset)))
    data=raw('bounded/trace')
    groups=data['groups']
    assert set(groups)=={k for k,t in a.items()if t['errors']}
    assert set(data['rows'])==set(groups)|set(data['peers'].values())
    assert len(groups)==176 and len(data['rows'])==248
    out=[['case','cause_group','goal','answers','v120_errors','trial_errors','v120_charge','trial_charge','v120_accepted','trial_accepted','steps_before','steps_after','first_changed_reply','first_changed_fields','changed_seller_actions','passing_peer']]
    def cell(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True)
    fields='step messages sent mandate cancelled cart_pause resumed ceiling term scope price_hold pending guard cart'.split()
    turns=[['case','cause_group','program','reply_ordinal','answer_json',*fields]]
    for k,t in sorted(a.items()):
        w=b[k]
        assert not w['errors']
        x,y=t['visit'],w['visit']
        assert x['effort']['steps']>=y['effort']['steps']and x['contacts']==y['contacts']
        if not t['errors']:continue
        n,key=k.split('/',1)
        c=base['inputs'][n][key]
        for label,visit in [('v120',x),('bounded',y)]:
            replies=[u for u in visit['states']if u['phase']=='reply']
            for i,(u,answer) in enumerate(zip(replies,c['answers'],strict=True)):
                turns.append([k,groups[k],label,i+1,cell(answer),*[cell(u[f])if f in u else'-' for f in fields]])
        first=changed='-'
        for i,(l,h)in enumerate(zip(*[[s for s in v['states']if s['phase']=='reply']for v in (x,y)],strict=True),1):
            if l!=h:
                first=i
                changed=','.join(sorted(k for k in set(l)|set(h)if l.get(k)!=h.get(k)))
                break
        out.append([k,groups[k],c['goal'],cell(c['answers']),','.join(t['errors']),'-',
                    x['result']['charge'],y['result']['charge'],len(x['result']['accepted']),len(y['result']['accepted']),
                    x['effort']['steps'],y['effort']['steps'],first,changed,int(x['actions']!=y['actions']),data['peers'][k]])
    table('failures',out)
    table('reply-sequence',turns)
    return dict(cases=len(out)-1,turns=len(turns)-1,groups=dict(Counter(groups.values())))
def panels():
    rows=[['stage','suite','arm','n','correct','gain','lost','new','bad_payment','bad_edit','miss']]
    for name in sorted(z.namelist()):
        if not name.endswith('.json'):continue
        k=name[:-5]
        prefix,group=k.split('/')
        d=doc(k)
        if 'archive'in d:assert sha(z.read('rows/'+d['archive']+'.xz'))==d['archive']
        if group in ('air','conditions','ceiling','unseen','holdout','negation','challenge','extra','joint','omission'):
            stats={n:v['all' if 'all'in v else 'air']for n,v in d['by'].items()}
        elif group in ('timing','later'):
            stats=d['by']
            for row in stats.values():row['gain']=row['correct']-stats['base']['correct']+row['lost']
        elif group.startswith('visits-'):
            stats={group[7:]:d['by']['all']}
            assert doc(prefix+'/meta')[group[7:]]==d['program']
            group='visits'
        else:continue
        for a,v in sorted(stats.items()):
            rows.append([prefix,group,a,v['n'],v['correct'],v.get('gain',v.get('gained',0)),v['lost'],v.get('new',v.get('new_error',0)),
                         v.get('payment',v.get('charged',0)),v.get('edit',v.get('edits',0)),v.get('miss',0)])
    table('experiments',rows)
    return len(rows)-1
def residuals():
    rows=[['panel','case','answers','expected_pay','expected_edit','base_errors','bounded_errors','charge','final_reply_event']]
    for name in ('challenge','extra','holdout','ceiling','negation','unseen'):
        panel=raw('bounded/'+name)
        base,arm=[panel['rows'][k] for k in ('base','selected')]
        for k,r in sorted(arm.items()):
            c=panel['inputs'][k]
            assert not set(r['errors'])-set(base[k]['errors']),(name,k)
            if r['errors']:
                rows.append([name,k,json.dumps(c['answers']),c['pay'],c.get('edit',True),','.join(base[k]['errors']),
                             ','.join(r['errors']),r['visit']['result']['charge'],json.dumps(r['events'][-1])])
    table('remaining',rows)
    assert len(rows)==189
    return dict(Counter(r[6]for r in rows[1:]))
def materials():
    columns=['base','intermediate','bounded','lookup']
    rows=[['panel','case','seller_material','brief_has_requirement','free_text_wish','active_requirements','expected_pay','expected_edit']+
          [a+'_'+k for a in columns for k in ('errors','charge','accepted')]]
    summary={}
    for name in ('joint','omission'):
        report=raw('bounded/'+name)
        control=report['rows']['base']
        earlier=raw('guarded/joint')if name=='joint'else report
        assert report['inputs']==earlier['inputs']and earlier['rows']['base']==control
        before=control|earlier['rows']['previous']
        trial=control|report['rows']['selected']
        lookup=control|report['rows']['lookup']if name=='joint'else{}
        stats=Counter()
        for key,c in sorted(report['inputs'].items()):
            values=[key,c['finish'],c['given'],c.get('wished',False),json.dumps(trial[key]['trace']['needs']),c['pay'],c['edit']]
            for dataset in (control,before,trial,lookup):
                if not dataset:values.extend(['-']*3);continue
                item=dataset[key]
                state=item['visit']['result']
                values.extend([','.join(item['errors'])or'-',state['charge'],len(state['accepted'])])
            errors=[set(x[key]['errors'])for x in (control,before,trial)]
            if 'payment'in errors[1]-errors[0]:
                assert c['finish']=='plastic'and 'edit'in errors[0] and 'payment'not in errors[2]
                stats['introduced_by_intermediate']+=1
            assert not errors[2]-errors[0]
            stats.update(n=1,unsafe_edits=int('edit'in errors[2]),missed=int('miss'in errors[2]))
            rows.append([name,*values])
        summary[name]=dict(stats)
    assert [summary[n]['introduced_by_intermediate']for n in ('joint','omission')]==[40,32]
    table('materials',rows)
    return summary
def history():
    x,y=R['prior']('screen-selected'),raw('bounded/screen-selected')
    counts=Counter()
    for n in x.keys()|y.keys():
        for k in x.get(n,{}).keys()|y.get(n,{}).keys():
            r,t=x.get(n,{}).get(k),y.get(n,{}).get(k)
            if r and t:assert r[:2]==t[:2]
            a=r[2]if r else t[1]
            b=t[2]if t else r[1]
            if a==b:continue
            assert dict(a,frames=b['frames'])==b
            counts['changed']+=1
            for l,h in zip(a['frames'],b['frames'],strict=True):
                counts.update(z for z in l.keys()|h.keys()if l.get(z)!=h.get(z))
    assert counts==dict(changed=2256,ceiling=3488,mandate=1896)
    for n in ('approval','constraints'):
        assert R['prior'](n)['rows']['selected']==raw('bounded/'+n)['rows']['selected']
    prior=R['raw'](J.parent/'v119-build/combined-Codex.json.xz')
    former=R['prior']('selected-revisions')
    trial=raw('bounded/selected-revisions')
    diff=Counter()
    for n,store in prior['base'].items():
        for k,record in store.items():
            ref=prior['delta']['selected'][n].get(k,record)
            a=former.get(n,{}).get(k,ref)
            b=trial.get(n,{}).get(k,ref)
            assert not set(b['errors'])-set(a['errors'])
            assert a['contacts']==b['contacts'] and len(b['actions'])<=len(a['actions'])
            if a['errors'] and not b['errors']:assert n=='art' and k.startswith('renew/')
            diff.update(n=1,before=int(not a['errors']),after=int(not b['errors']),changed=int(a!=b))
    assert diff['n']==3080 and diff['after']==3048
    return dict(frames=dict(counts),revisions=dict(diff))
def validate():
    assert sys.version_info[:2]==(3,12) and __debug__
    assert sha((T['F']/'agent_v120.py').read_bytes())==T['I']['PIN']
    for name,(q,out,script)in stages.items():
        meta=doc(name+'/meta')
        assert meta['base']==T['I']['META']
        if '--all-sources'in sys.argv or name=='bounded'and '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:
                env=runpy.run_path(str(J/(script+'-Codex.py')))
                b=env.get('T',env)['build'](Path(d))
                assert b=={k:v for k,v in meta.items()if k!='base110'}
    proposal=doc('bounded/meta')['selected']
    assert doc('kept/meta')['selected']==doc('stamp/meta')['previous']==doc('guarded/meta')['previous']
    assert doc('guarded/meta')['selected']==doc('bounded/meta')['previous'] and proposal['bytes']==899996
    assert doc('kept/meta')['previous']==doc('broad/meta')['selected']
    assert doc('first/visits-blind')['by']['all']['new_charge']==40
    assert doc('first/visits-record')['by']['all']['lost']==24
    assert doc('first/challenge')['by']['selected']['all']['lost']==12
    assert doc('second/extra')['by']['selected']['all']['lost']==8
    assert doc('broad/visits-selected')['by']['all']['lost']==40
    assert doc('broad/screen-selected')['results']['field']['changes']['lost']==48
    assert 'digit/eight/restart' in doc('broad/rejections')['products']
    assert doc('stamp/challenge')['by']['selected']['all']['correct']==360
    assert doc('kept/expiry')['by']['unaltered']['open_after_cart_move']==36
    for name in ['old-message','old-cart','missing']:assert not doc('kept/expiry')['by'][name]['paid']
    assert doc('stamp/visits-selected')['by']['all']['lost']==24
    j=doc('guarded/joint')['by']
    assert [j[a]['all']['payment']for a in ('base','previous')]==[36,40] and j['previous']['all']['new']==40
    assert [j[a]['all']['correct']for a in ('base','previous','selected','lookup')]==[88,216,136,304]
    assert doc('kept/joint')['by']['lookup']['all']['correct']==384
    omission=doc('bounded/omission')['by']
    assert [omission[a]['all']['correct']for a in ('base','previous','selected')]==[80,112,80]
    assert omission['previous']['all']['new']==omission['previous']['all']['payment']==32
    assert doc('bounded/joint')['by']['selected']['all']['edit']==168
    for name,expected in dict(challenge=360,extra=300,holdout=256,unseen=240,ceiling=192,negation=96,
                              air=200,conditions=316,timing=488,later=112,joint=136,omission=80).items():
        v=doc('bounded/'+name)['by']['selected']
        v=v.get('all',v)
        assert v['correct']==expected and not v['lost']and not v['new'],(name,v)
    for name in ('joint','omission'):
        by=doc('bounded/'+name)['by']
        assert not by['selected']['all']['lost'] and not by['selected']['all']['new']
        records=raw('bounded/'+name)
        control=records['rows']['base']
        final=control|records['rows']['selected']
        assert not any(set(b['errors'])-set(control[k]['errors'])for k,b in final.items())
    dep=doc('bounded/map')
    assert dep['program']['source']==proposal['sha256']and dep['control']['source']==T['I']['PIN']
    assert sum(dep['stats'].values())==20063 and not dep['program']['unresolved'] and dep['loads']['loads']==47169
    assert sum(t['n']for t in doc('bounded/screen-selected')['results'].values())==39554
    assert doc('bounded/full-selected')['stats']['protected']['lost']==0
    v=doc('bounded/visits-selected')['by']['all']
    assert v['correct']==3880 and v['gain']==176 and not any(v[k]for k in
        'new_error lost charged miss edits altered_contacts altered_model extra_read extra_step extra_edit over higher_cost requests unfinished'.split())
    assert doc('bounded/visits-selected')['digest']==doc('kept/visits-selected')['digest']
    assert doc('bounded/expiry')['by']==doc('kept/expiry')['by']
    results=dict(freeze=T['freeze'],control=T['I']['META'],proposal=proposal,archive=sha(archive.read_bytes()),
                 comparisons=panels(),mixed=v,recovered=ledger(),remaining=residuals(),historical=history(),material=materials())
    results['files']={p.name:sha(p.read_bytes())for p in sorted(J.glob('*-Codex.*'))if p.suffix in ('.py','.tsv')}
    return results
if __name__=='__main__':
    if '--collect'in sys.argv:collect(Path(sys.argv[sys.argv.index('--collect')+1]))
    with zipfile.ZipFile(archive)as z:
        if '--read'in sys.argv:
            k=sys.argv[sys.argv.index('--read')+1]
            print(json.dumps(raw(k)if '--rows'in sys.argv else doc(k),indent=1))
        else:
            record=validate()
            p=J/'decision-Codex.json'
            if '--collect'in sys.argv:p.write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
            assert json.loads(p.read_bytes())==record
            print(record['proposal'],record['historical'])
