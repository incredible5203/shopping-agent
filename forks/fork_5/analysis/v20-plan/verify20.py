"""Recompute the decision, negative controls and task ledgers from recorded offline evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace20 import *
from itertools import zip_longest
import csv, io

def digest(d):
    return sha(encode(d).encode())

def ledger(arm,keys):
    with patch.object(score,'control',lambda name:get('v19',name)),patch.object(
            score,'saved',lambda key:get(arm,key.removeprefix(arm+'-'))):
        data,table=score.ledger(arm,keys)
    return score.totals(data),data,table.replace(',v18,',',v19,',1)

def language_trials():
    full=(*score.PAIRED,'last')
    for k in full:
        assert digest(get('v19',k))==tests.saved(k)['trial'],k
        assert get(FINAL,k)==get('QPSLVE',k),k
    small=('probe','fresh19','edge','last')
    parts={a:ledger(a,small)[0] for a in ('v19','space','Q','P','QP','S','SE','L','LE','V','VE','SLV','SLVE',
                                          'short-local-single','QPSLVE',FINAL)}
    allarms={a:ledger(a,full)[0] for a in ('v19','axis','local','separate-QPSLVE','multi-QPSLVE','scoped-QPSLVE',
                                         'QPSLVE',FINAL)}
    result,groups,table=ledger(FINAL,full)
    assert (result['correct'],result['gain'],result['loss'],result['new_wrong'])==(1123,93,0,0)
    assert allarms['axis']['loss']==27 and allarms['axis']['new_wrong']==46
    assert allarms['local']==allarms['v19'] and len(table.splitlines())==1299
    late={}
    for arm in ('v19',FINAL):
        d=get(arm,'late')
        assert len(d)==28
        late[arm]=score.stats(get('v19','late'),d,'final_confirmation')
        if arm==FINAL:assert not late[arm]['loss'] and not late[arm]['new_wrong']
    return dict(ablation=parts,panels=allarms,groups=groups,late=late),table

def catalogue():
    old=get('v19','profile')
    groups={}
    for a in ('v19','axis','wide','strict','separate','multi','scoped','focus','guard','observe','covered','payonly',
              'rich','local','short-local-single',FINAL):
        d=read('data/profile-'+a+'.json.xz') if a in ('axis','strict') else get(a,'profile')
        assert d.keys()==old.keys()
        groups[a]=dict(cases=len(d),total=sum(v['correct'] for v in d.values()),groups=sum(v['groups'] for v in d.values()),
             losses=[k for k,v in d.items() if not v['correct'] and old[k]['correct']],
             gains=[k for k,v in d.items() if v['correct'] and not old[k]['correct']],
             missed=[k for k,v in d.items() if not v['correct'] and '/right/' in k],
             wrong=[k for k,v in d.items() if not v['correct'] and '/other/' in k],
             detail=profile20.metrics(d))
    assert get('short-local-single','profile')==get(FINAL,'profile') and not groups[FINAL]['losses']
    assert groups[FINAL]['total']==304 and len(groups['strict']['losses'])==8
    for a in ('local','short-local-single',FINAL):assert get(a,'older')==get('v19','older')
    evo={}
    baseline=get('v19','evolve')
    assert baseline==read('evolution20.json')['cases']
    for a in ('v19','rich','covered','payonly','local','short-local-single',FINAL):
        rows=get(a,'evolve')
        evo[a]=evolution20.metrics(rows)
        if a==FINAL:
            for k,events in baseline.items():
                for step,b in events.items():
                    r=rows[k][step]
                    assert (not b['grouped'] or r['grouped']) and (not b['attributed'] or r['attributed'])
                    assert r['wrong']<=b['wrong'] and r['lost']<=b['lost']
    return dict(profile=groups,evolution=evo)

def endpoint_trials():
    arms=('v19',FINAL)
    panels={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('group case v19 selected actions_changed first_request steps_delta contacts_delta micro_delta end_before end_after'.split())
    for key in ('products','challenge','pairs','combined','refresh','bill','fees','quotes'):
        old,rows=(get(a,key) for a in arms)
        if key=='quotes':
            assert old==rows==get('short-cashREF-bound',key)
            other=get(LOOSE,key)
            assert [k for k in rows if other[k]!=rows[k]]==['no-stock']
            assert other['no-stock']['actions']==rows['no-stock']['actions']
        if key=='challenge':
            assert sorted(k for k,v in rows.items() if v['outcome']=='pay')==['no-read','ok','reverse']
        assert old.keys()==rows.keys()
        def s(r):return r.get('result',r['outcome'])
        changes,steps=[],[]
        for k,r in rows.items():
            b=old[k]
            assert b.get('input')==r.get('input') and r['paid']<=48855 and len(r['terminal'])<=1
            if s(b) in ('correct','pending'):assert s(b)==s(r),(key,k)
            if s(r) in ('wrong','unverified','unsupported','side-effect','hidden'):
                assert s(r)==s(b) and r['terminal']==b['terminal'],(key,k)
            first=next((i for i,(l,h) in enumerate(zip_longest(b['models'],r['models']),1) if l!=h),0)
            if first:changes.append(k)
            if r['actions']!=b['actions']:steps.append(k)
            table.writerow([key,k,s(b),s(r),int(k in steps),first,r['steps']-b['steps'],
                         len(r.get('contacts',[]))-len(b.get('contacts',[])),r['paid']-b['paid'],b.get('end',''),r.get('end','')])
        def totals(d):
            return dict(n=len(d),outcomes=Counter(s(v) for v in d.values()),steps=sum(v['steps'] for v in d.values()),
                        requests=sum(v['requests'] for v in d.values()),contacts=sum(len(v.get('contacts',[])) for v in d.values()),
                        paid=sum(v['paid'] for v in d.values()),peak=max(v['paid'] for v in d.values()),
                        peak_steps=max(v['steps'] for v in d.values()))
        panels[key]=dict(before=totals(old),after=totals(rows),actions=len(steps),requests=len(changes),
              transitions=Counter(s(old[k])+' to '+s(v) for k,v in rows.items() if s(old[k])!=s(v)))
    for a in ('allfacts','native','contradiction'):
        m=products20.metrics(get('v19','products'),get(a,'products'))
        panels[a]=dict(changed=m['changed'],loss=m['lost_correct'])
    assert len(panels['allfacts']['loss'])==2
    return panels,buf.getvalue()


def retained():
    audit=get(FINAL,'compare')
    digest_now=audit['sha256']
    assert audit['control']==pin() and identity(FINAL)=={'sha256':digest_now,'bytes':audit['bytes']}
    assert audit['reachable']==1131 and not audit['new_matches']
    peers=sorted(r['sha256'] for r in read('../v19/audit.json')['comparisons'])
    assert len(peers)==audit['peers']==477 and digest(peers)==audit['inventory']
    assert set(audit['changed'])==set().union(*(v['events'] for v in read('trace.json.xz').values()))
    assert read('rejected.json')['count']==104
    for key in ('stress','stores','holdout','edges','fresh','more'):
        assert digest(get(FINAL,key))==tests.saved(key)['trial'],key
    for key in (*tests.DIRECT,'oldstores','prices','reasons'):
        assert get(FINAL,key)==tests.saved(key),key
    left,right=language.lab.saved('paths'),get(FINAL,'paths')
    assert [k for k in left if left[k]!=right[k]]==['brand']
    assert right['brand']==get(FINAL,'contexts')['brand']
    left,right=language.lab.saved('controls'),get(FINAL,'controls')
    for records in (left,right):
        for v in records.values():
            for e in v['events']:e.pop('line',None)
    assert len(left)==27 and left==right
    left,right=tests.saved('traces'),get(FINAL,'traces')
    for records in (left,right):
        for v in records.values():
            for e in v['events'].values():e.pop('lines',None)
    assert len(left)==24 and left==right
    history=get(FINAL,'history')
    prior=tests.saved('history')
    for k in prior['matched']:assert history[k]['digest']==history19.strict(k,digest_now)
    assert history['tail']['digests']['previous']==history19.previous(digest_now)
    checks=language.verify15.earlier(history)
    assert checks==prior['checks']
    assert normalize(graph())==read('dependencies.json.xz')
    steps=['short','short-local-single','short-local-single-QPSLVE','short-local-single-QPSLVE-safe-verified',
           FINAL.removesuffix('-fee'),FINAL]
    stages={k:identity(k) for k in steps}
    assert read('evolution20.json')['sha256']==SHA
    return dict(control=pin(),stages=stages,history=checks,audit=audit,layout=layout20.layout(True)[1])

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py') and p.name!='summary.json'))
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def write_or_check(path,data):
    if '--record' in sys.argv:save(path,data)
    if path.endswith('.csv'):assert (HERE/path).read_text()==data
    else:assert read(path)==normalize(data)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    check=retained()
    results,table=language_trials()
    end,csvdata=endpoint_trials()
    details=catalogue()
    mix=read('mixed.json.xz')
    assert [len(mix[k]['stats']['lost_correct']) for k in ('full','exact','word','atomic',FINAL)]==[20,16,4,4,0]
    assert mix[FINAL]['stats']['outcomes']==mix['v19']['stats']['outcomes']
    forms=read('spectrum.json')
    assert forms['summary']['one-shelf']==dict(cases=36,control=10,trial=22)
    assert forms['summary']['separate']==dict(cases=36,control=36,trial=36)
    details.update(lines=forms['summary'],mixed={k:v['stats']['outcomes'] for k,v in mix.items()})
    write_or_check('answers.csv',table)
    write_or_check('endings.csv',csvdata)
    write_or_check('summary.json',dict(verification=check,answers=results,stores=end,catalogue=details,inputs=manifest()))
    print(FINAL,identity(FINAL))
    print(len(manifest()),'pinned files,',len(table.splitlines())-1,'answer rows,',len(csvdata.splitlines())-1,'store rows')
