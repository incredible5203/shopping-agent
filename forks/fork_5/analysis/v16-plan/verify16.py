"""Verify the frozen v15 investigation, including unsuccessful interventions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from final16 import *
import witness16

def series(lane):
    group={}
    for prefix in ('','refined-','closed-','decision-','final-'):
        name=prefix+lane
        if not (HERE/(name+'.json.xz')).exists():continue
        for arm,result in saved(name).items():
            if arm in group:assert result==group[arm],(arm,name)
            group[arm]=result
    return group
def lanes():
    for lane in ('panel','shapes','extra','contexts','hard'):
        data=series(lane)
        if lane in ('contexts','hard'):
            for key in data['v15']:yield key,{k:g[key] for k,g in data.items()}
        else:yield lane,data

def outcome(old,rows,kind):
    assert old.keys()==rows.keys()
    for k,r in rows.items():
        assert r['expected']==old[k]['expected']
        assert r['steps']==len(r['actions'])<=55 and r['messages']<=2
        assert r['paid']==len(r['requests'])*1000<=48855
        assert r['actual']==r['cart'] if r['actual'] else r['finish']=='decline'
        assert (r['actual']==r['expected'])==r['correct']
        assert r['actions'][-1]['name']==('submit_purchase' if r['actual'] else 'decline')
        assert sum(a['name'] in ('submit_purchase','decline') for a in r['actions'])==1
        if r['actual']:
            if not (k.startswith('plain/') or (kind=='panel' and k.endswith('/0'))):assert r['consent']
            assert sum(p['price']*r['actual'].get(p['id'],0) for p in r['products'])<=20
            assert all(p['stock_ok'] for p in r['products'] if p['id'] in r['actual'])
    return dict(cases=len(rows),correct=sum(v['correct'] for v in rows.values()),
        purchases=sum(v['correct'] and bool(v['actual']) for v in rows.values()),
        necessary=sum(v['correct'] and not v['actual'] for v in rows.values()),
        wrong=[k for k,v in rows.items() if not v['correct'] and v['actual']],
        missed=sum(not v['correct'] and not v['actual'] for v in rows.values()),
        new_wrong=[k for k,v in rows.items() if not v['correct'] and v['actual'] and v['actual']!=old[k]['actual']],
        gain=[k for k,v in rows.items() if v['correct'] and not old[k]['correct']],
        loss=[k for k,v in rows.items() if not v['correct'] and old[k]['correct']],
        steps=sum(v['steps'] for v in rows.values()),peak=max(v['steps'] for v in rows.values()),
        actions_changed=sum(v['actions']!=old[k]['actions'] for k,v in rows.items()),
        calls_changed=sum(v['requests']!=old[k]['requests'] for k,v in rows.items()),
        messages=sum(v['messages'] for v in rows.values()),paid=sum(v['paid'] for v in rows.values()))
def ledger():
    results={}
    records=[]
    for name,data in lanes():
        old=data['v15']
        stats={k:outcome(old,v,name) for k,v in data.items()}
        results[name]=stats
        assert not stats[FINAL]['new_wrong'] and not stats[FINAL]['loss']
        for key,row in data[FINAL].items():
            start=old[key]
            line=dict(group=name,case=key,expected=json.dumps(row['expected']),v15=json.dumps(start['actual']),
                      chosen=json.dumps(row['actual']),before=int(start['correct']),after=int(row['correct']),
                      actions_changed=int(start['actions']!=row['actions']),requests_changed=int(start['requests']!=row['requests']))
            for col in ('steps','messages','paid'):line[col+'_delta']=row[col]-start[col]
            records.append(line)
    f=io.StringIO()
    w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(records)
    return results,f.getvalue()

def retained():
    reference=buildtests.saved('stress')
    groups={}
    for arm in ('FS','FGS','FGSA','FPS','YPS','ZPT',FINAL):
        h=saved(arm+'-history')
        s=saved(arm+'-stress')
        if arm=='FGSA':
            diff=[(v[tests.CHOSEN][i],reference[g][tests.CHOSEN][i]) for g,v in s.items() for i in v[tests.CHOSEN]
                  if v[tests.CHOSEN][i]!=reference[g][tests.CHOSEN][i]]
            assert len(diff)==751 and all({f for f in a if a[f]!=b[f]}=={'contacts','requests','wire'} for a,b in diff)
            assert not h['restored']['matched'] and h['tail']['unmatched']
            groups[arm]=dict(changed=len(diff),failures=['earlier','edges','panel','restored','tail'])
        else:
            assert s==reference
            groups[arm]=verify15.earlier(h)
        if (HERE/(arm+'-controls.json.xz')).exists():
            assert saved(arm+'-stores')==buildtests.saved('stores')
            left,right=saved(arm+'-controls'),buildtests.saved('controls')
            for g in (left,right):
                for v in g.values():
                    for row in v['events']:row.pop('line',None)
            assert left==right
        if (HERE/(arm+'-paths.json.xz')).exists():
            assert saved(arm+'-holdout')==buildtests.saved('holdout')
            old=buildtests.saved('paths')
            new=saved(arm+'-paths')
            assert {k for k in old if old[k]!=new[k]}=={'contacts','brand'}
            for g in ('seller','hearing'):
                assert {k for k in old['contacts'][g] if old['contacts'][g][k]!=new['contacts'][g][k]}==(
                        {'later-only'} if g=='seller' else {'reader-omitted'})
            assert new['brand']==series('contexts')[FINAL]['brand']
    return groups
def checks():
    e=series('edges')
    m=series('more')
    for key in ('ordinary','amount','no_read'):
        assert e[FINAL][key]==e['v15'][key]
    assert e['N']['hearing']['preference']['changed']
    assert {k for k,v in e[FINAL]['hearing'].items() if v['changed']}=={'after','avoid','no','space','unseen'}
    assert e['C']['ownership']['dropped']['ids'] and not e['G']['ownership']['dropped']['ids']
    assert e['v15']['brand']['trace']['checks'][0]==dict(owner='brand',ids=[],named=[],fits={'X-01':True,'X-02':False},selected=None)
    changed={a:sorted(k for k,v in g['seller'].items() if v!=m['v15']['seller'][k]) for a,g in m.items()}
    assert changed['S']==['ambiguous','conflict','dropped']
    assert changed[FINAL]==changed['T']==['ambiguous','conflict','nested']
    for k in changed[FINAL]:
        assert m['v15']['seller'][k]['outcome']=='pay' and m[FINAL]['seller'][k]['outcome']=='leave'
    return changed
def summary():
    deps=saved('dependencies')
    assert deps==normalize(inventory()) and len(deps['functions'])==1128 and len(deps['fields'])==518
    results,effects=ledger()
    assert effects==(HERE/'effects.csv').read_text()
    assert [len(results['panel'][k]['wrong']) for k in ('v15','G','YV',FINAL)]==[6,12,0,0]
    assert [len(results['cross'][k]['wrong']) for k in ('v15','FGSA','FPS',FINAL)]==[8,16,4,1]
    assert [results['brand'][k]['correct'] for k in ('v15','G',FINAL)]==[17,45,25]
    assert results['ordinary'][FINAL]['correct']==45
    assert [results['consent'][k]['correct'] for k in ('v15','A',FINAL)]==[16,18,16]
    assert {k for k in results['extra'][FINAL]['wrong']}=={'Q/dark'}
    assert results['cross'][FINAL]['wrong']==['Q/full/shade-lost']
    arms=set(series('edges'))|set(series('more'))
    for lane,data in results.items():arms.update(data)
    sources={}
    for arm in sorted(arms):
        raw=variant(arm).encode()
        sources[arm]=dict(bytes=len(raw),sha256=sha(raw))
        if (HERE/(arm+'-compare.json.xz')).exists():
            audit=saved(arm+'-compare')
            assert all(audit[k]==v for k,v in sources[arm].items())
            assert not audit['new_matches'] and audit['peers']==470 and audit['control']==pin()
    assert sources['v15']['sha256']==SHA and sources[FINAL]['bytes']==883132
    files={p.name:sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.is_file() and p.suffix in ('.csv','.xz','.json','.md','.py') and p.name not in ('summary.json','README.md')}
    return normalize(dict(control=pin(),selected=FINAL,source=sources,seller=checks(),experiments=results,
                          regressions=retained(),digests=files))
def full():
    for file in sorted(HERE.glob('*.json.xz')):
        stem=file.name[:-8]
        if stem=='dependencies':continue
        data=saved(stem)
        first,_,last=stem.partition('-')
        if first.isupper():actual=collect(last,first)
        else:actual=review(last or first,tuple(data))
        assert actual==data,stem
        print('Reproduced',stem,flush=True)
if __name__=='__main__':
    assert __debug__
    pin()
    assert witness16.run()==read('activation.json')
    if '--full' in sys.argv:full()
    if '--record' in sys.argv:
        write('effects.csv',ledger()[1])
        write('summary.json',summary())
    assert summary()==read('summary.json')
    print('Verified v15 inventory, paired experiments and frozen controls. Selected',FINAL,flush=True)
