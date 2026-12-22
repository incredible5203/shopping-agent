"""Pin every trial, distinguish observed changes from outcomes and retain complete observations."""
from pathlib import Path
from collections import Counter
import csv,io,json,lzma,sys,runpy,zipfile,tempfile
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
E=T['E'];B=T['B']
sha=E['sha']
archive=J/'observations-Codex.zip'
stages=dict(first=('plan','results','trials'),second=('revised','decision','revised'),third=('verified','final','final'),choice=('locked','proof','choice'),scope=('scope','bound','scope'))
def collect(root):
    data={}
    for name,(q,out,script)in stages.items():
        f=root/out
        for d in [f,root/q]:
            for p in sorted(d.glob('*-Codex.json*')):
                if p.name.endswith('.json.xz'):continue
                k=name+'/'+p.stem[:-6]
                b=p.read_bytes()
                dct=json.loads(b)
                data[k+'.json']=b
                if 'archive'in dct:
                    raw=p.with_suffix('.json.xz').read_bytes()
                    assert sha(raw)==dct['archive']
                    data['rows/'+sha(raw)+'.xz']=raw
        data[name+'/meta.json']=(root/q/'meta.json').read_bytes()
        if name in ('second','third'):
            assert 'AssertionError'in(f/'screen.log').read_text()
        if name in ('choice','scope'):
            for test in 'accounting approval bindings ceiling conditions constraints decimal dialogue entry full holdout increases interactions isolated merchant panels products reindexed revisions screen timing trace'.split():
                if name=='scope' and test=='interactions':continue
                if name=='scope' and test=='reindexed':test='dependencies'
                assert (f/(test+'.done')).read_text().strip()=='ok'
            assert 'reverse selected '+json.loads(data[name+'/selected-visits.json'])['digest']in(f/'panels.log').read_text()
            assert (f/'conditions.log').read_text().count('reverse exact')==2
            (J/'exposure-Codex.tsv').write_bytes((f/'exposure-Codex.tsv').read_bytes())
    with zipfile.ZipFile(archive,'w')as z:
        for key,b in sorted(data.items()):
            z.writestr(zipfile.ZipInfo(key,date_time=(2026,12,22,0,0,0)),b,compress_type=zipfile.ZIP_STORED if key.endswith('.xz')else zipfile.ZIP_DEFLATED)
def doc(k):return json.loads(z.read(k+'.json'))
def raw(k):
    h=doc(k)['archive']
    b=z.read('rows/'+h+'.xz')
    assert sha(b)==h
    return json.loads(lzma.decompress(b))
def read(n):return json.loads((B/(n+'-Codex.json')).read_text())
def before(n):return E['raw'](B/(n+'-Codex.json.xz'))
def table(name,rows):
    s=io.StringIO()
    csv.writer(s,delimiter='\t',lineterminator='\n').writerows(rows)
    p=J/(name+'-Codex.tsv')
    if '--collect'in sys.argv:p.write_text(s.getvalue())
    assert p.read_text()==s.getvalue()
def ledger():
    groups={r['case']:r for r in csv.DictReader((T['U']/'failures-Codex.tsv').open(),delimiter='\t')if r['reference_errors']!='-'}
    base=raw('scope/base-visits')
    a=base['rows']
    assert len(a)==3880 and sha(E['pack'](a))==read('selected-visits')['digest']
    b=a|raw('scope/selected-visits')['rows']
    assert sha(E['pack'](b))==doc('scope/selected-visits')['digest']
    assert sorted(groups)==sorted(k for k,t in a.items()if t['errors'])
    out=[['case','cause_group','goal','answers','v119_errors','trial_errors','v119_charge','trial_charge','v119_accepted','trial_accepted','steps_before','steps_after','first_changed_reply','first_changed_fields','changed_seller_actions']]
    def cell(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True)
    fields='step messages sent mandate cancelled cart_pause resumed ceiling term scope price_hold pending guard cart'.split()
    turns=[['case','cause_group','program','reply_ordinal','answer_json',*fields]]
    counts={};extra=Counter()
    for k,t in a.items():
        w=b[k]
        assert not set(w['errors'])-set(t['errors'])
        x,y=t['visit'],w['visit']
        if x['effort']['steps']<y['effort']['steps']:
            assert t['errors']and not w['errors']
            diff=y['effort']['steps']-x['effort']['steps']
            assert diff==y['effort']['edits']-x['effort']['edits']
            extra[diff]+=1
        if not t['errors']:continue
        n,key=k.split('/',1)
        g=groups[k]
        c=base['inputs'][n][key]
        r=counts.setdefault(g['cause_group'],Counter())
        r.update(n=1,remaining=int(bool(w['errors'])),recovered=int(not w['errors']))
        for label,visit in [('v119',x),('scope',y)]:
            replies=[u for u in visit['states']if u['phase']=='reply']
            for i,(u,answer) in enumerate(zip(replies,c['answers'],strict=True)):
                turns.append([k,g['cause_group'],label,i+1,cell(answer),
                              *[cell(u[f])if f in u else'-' for f in fields]])
        first=changed='-'
        for i,(l,h)in enumerate(zip(*[[s for s in v['states']if s['phase']=='reply']for v in (x,y)]),1):
            if l!=h:
                first=i
                changed=','.join(sorted(k for k in set(l)|set(h)if l.get(k)!=h.get(k)))
                break
        out.append([k,g['cause_group'],c['goal'],json.dumps(c['answers'],ensure_ascii=False),','.join(t['errors']),','.join(w['errors'])or'-',
                    x['result']['charge'],y['result']['charge'],len(x['result']['accepted']),len(y['result']['accepted']),
                    x['effort']['steps'],y['effort']['steps'],first,changed,int(x['actions']!=y['actions'])])
    assert len(out)==249 and len(turns)==1905 and extra=={1:20,2:20}
    table('failures',out)
    table('reply-sequence',turns)
    return counts
def panels():
    rows=[['stage','suite','arm','n','correct','gain','lost','new','bad_payment','bad_edit','miss']]
    for name in sorted(z.namelist()):
        if not name.endswith('.json'):continue
        k=name[:-5]
        prefix,group=k.split('/')
        d=doc(k)
        if 'archive'in d:assert sha(z.read('rows/'+d['archive']+'.xz'))==d['archive']
        if group in ('air','conditions','ceiling','unseen','holdout','price-interaction','negation'):
            stats={n:v['all']for n,v in d['by'].items()}
        elif group in ('timing','later'):
            stats=d['by']
            for row in stats.values():row['gain']=row['correct']-stats['base']['correct']+row['lost']
        elif group.endswith('-visits')and 'by'in d:
            stats={group[:-7]:d['by']['all']}
            group='visits'
        else:continue
        for a,v in sorted(stats.items()):
            rows.append([prefix,group,a,v['n'],v['correct'],v.get('gain',v.get('gained',0)),v['lost'],v.get('new',v.get('new_error',0)),
                         v.get('payment',v.get('charged',0)),v.get('edit',v.get('edits',0)),v.get('miss',0)])
    table('experiments',rows)
    return len(rows)-1
def check_screen():
    x,y=before('screen-selected'),raw('scope/screen-selected')
    counts=Counter()
    for n in x.keys()|y.keys():
        for k in x.get(n,{}).keys()|y.get(n,{}).keys():
            r,t=x.get(n,{}).get(k),y.get(n,{}).get(k)
            if r and t:assert r[:2]==t[:2]
            a=r[2]if r else t[1]
            b=t[2]if t else r[1]
            if a==b:continue
            assert dict(a,attempts=b['attempts'],frames=b['frames'])==b
            assert len(a['attempts'])==len(b['attempts'])
            counts['changed']+=1
            counts['attempts']+=int(a['attempts']!=b['attempts'])
            for l,h in zip(a['attempts'],b['attempts']):
                if l!=h:
                    assert dict(l,pay_veto=h['pay_veto'])==h and not h['dispatched']
                    counts['withheld']+=1
            for l,h in zip(a['frames'],b['frames'],strict=True):
                counts.update(z for z in l if l[z]!=h.get(z))
    assert counts==dict(changed=3808,attempts=80,withheld=168,ceiling=7624,term=832)
    return counts
def validate():
    assert sha((T['F']/'agent_v119.py').read_bytes())==T['I']['PIN']
    assert read('validation')['program']==doc('scope/meta')['base']
    for name,(q,out,script)in stages.items():
        meta=doc(name+'/meta')
        if '--source'in sys.argv:
            with tempfile.TemporaryDirectory()as d:
                env=runpy.run_path(str(J/(script+'-Codex.py')))
                b=env.get('T',env)['build'](Path(d))
                assert b=={k:v for k,v in meta.items()if k!='base110'}
        rec=doc(name+'/bindings')
        for k,v in rec['summary'].items():
            assert meta[k]==rec['programs'][k]
            assert v['changed']+v['matched']+v.get('removed',0)==20049 and v['unmatched']==0
    proposal=doc('scope/meta')['selected']
    old=doc('choice/meta')['selected']
    assert old==doc('scope/meta')['previous']
    a=doc('choice/negation')['by']['selected']['all']
    r=doc('scope/negation')['by']
    assert a==r['previous']['all'] and a['new']==a['lost']==16
    assert [r[k]['all']['correct'] for k in ('base','previous','repriced','selected')]==[68,72,76,96]
    assert r['selected']['all']==dict(n=96,correct=96,gain=28,new=0,lost=0,more=0)
    observations=raw('scope/negation')['rows']
    assert observations['previous']==raw('choice/negation')['rows']['selected']
    for case in ('first/0/full/direct','after-delay/0/full/direct'):
        x,y=(observations[arm][case]for arm in ('previous','selected'))
        assert x['errors']==['payment'] and not y['errors']
        assert x['events'][-1][1:]==[[503,False],'hold',[503,False],'',[503,False],'']
        assert y['events'][-1][1:]==[[503,False],'hold']*3
    dep=doc('scope/dependencies')
    assert dep['base']['source']==T['I']['PIN'] and dep['proposal']['source']==proposal['sha256']
    assert not dep['proposal']['unresolved'] and dep['proposal']['name_slots']==20063 and dep['after']['counts']['loads']==47080
    assert len((J/'exposure-Codex.tsv').read_text().splitlines())==620
    assert doc('scope/trace-pairs')['turns']==dict(base=3510,selected=3510)
    assert sum(t['n']for t in doc('scope/separate')['selected'].values())==3880
    assert doc('first/ceiling')['by']['blanket']['all']['lost']==4
    assert doc('second/selected-visits')['by']['all']['new_charge']==8
    for stage in ('second','third'):
        assert doc(stage+'/screen-selected')['results']['studio']['changes']['lost']==48
        assert doc(stage+'/full-selected')['stats']['protected']['lost']==48
    assert doc('third/holdout')['by']['selected']['all']['lost']==4
    assert [doc('choice/interaction')['by'][k]['writes']for k in ('base','repriced','single','keep','selected')]==[0,48,0,48,0]
    assert [doc('choice/price-interaction')['by'][k]['all']['lost']for k in ('base','repriced','single','keep','selected')]==[0,4,4,0,0]
    v=doc('scope/selected-visits')['by']['all']
    assert [v[k]for k in 'n correct gain lost new_error charged edits miss extra_step altered_model higher_cost'.split()]==[3880,3704,72,0,0,80,40,64,40,0,0]
    for k,target in [('air',200),('conditions',316),('ceiling',192),('unseen',240),('holdout',232),('timing',460),('later',96)]:
        r=doc('scope/'+k)['by']['selected']
        r=r.get('all',r)
        assert r['correct']==target and r['new']==r['lost']==0
    for name in ('entry','accounting'):
        assert not any(raw('scope/'+name).values())
    assert raw('scope/increase')==before('increase')
    assert doc('scope/subcent')['by']=={'n':70,'agent over':8,'integer missed':10,'integer over':10}
    outcomes=doc('scope/dispatch')['by']
    for arm,correct in [('base',32),('dialogue',32),('polarity',64),('selected',64)]:
        cases=[v for k,v in outcomes[arm].items()if '/'in k]
        assert sum(v['n']for v in cases)==64 and sum(v['correct']for v in cases)==correct
        assert not any(v['lost']for v in cases)
    assert raw('scope/selected-visits')==raw('choice/selected-visits')
    for n in ('approval','constraints'):
        d=raw('scope/'+n)['rows']
        assert d['base']==d['selected']==before(n)['rows']['selected']
    assert doc('scope/dialogue')['by']['all']['changed']==0
    for k,target in [('chronological',8208),('protected',552)]:
        t=doc('scope/full-selected')['stats'][k]
        assert t['correct']==target and not any(t.get(n)for n in ('new','lost','effect','increased_edits','increased_charges'))
    assert doc('scope/products')['panels']['pairs']['stats']['correct']==4328
    prev=before('combined')
    for n,rows in raw('scope/selected-revisions').items():
        for k,t in rows.items():
            a=prev['delta']['selected'][n].get(k,prev['base'][n][k])
            assert dict(a,digest=t['digest'])==t
    assert sum(t['n']for t in doc('scope/screen-selected')['results'].values())==39554
    return dict(control=T['I']['PIN'],freeze=T['PIN'],proposal=proposal,superseded=old,release=False,archive=sha(archive.read_bytes()),
                paired=panels(),mixed=v,residuals=ledger(),historical=check_screen(),
                files={p.name:sha(p.read_bytes())for p in sorted(J.glob('*-Codex.*'))if p.suffix in ('.py','.tsv')})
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
            print(record['proposal'],record['residuals'])
