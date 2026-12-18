"""Verify the frozen baseline, every disposable source digest and the decision evidence."""
from pathlib import Path
import argparse, csv, io, json, re, subprocess, sys
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import follow4 as f
from matrix4 import o,d
from follow4 import PRE,FINAL
HERE=o.HERE
one=d.one
PLAN=o.FORK/'update-plan-agent-v4-Codex-2026-12-18.md'

def paired():
    a=o.read('matrix.json')
    b=o.read('decision.json')
    for section in ('episodes','multi','extra'):
        assert b['matched'][section]==len(a[section])
    for section in ('episodes','fresh','multi','extra','tests','limits'):
        old=one(a[section],'v3')
        new=one(b['later'],FINAL) if section=='tests' else one(b[section],FINAL) if section=='fresh' else one(a[section],PRE)
        assert old.keys()==new.keys()
        yield section,old,new

def flat(section,r):
    actions=r.get('wire',r.get('actions',r.get('steps')))
    contacts=len(r.get('contacts',r.get('contact',[]))) if section!='extra' else sum(x['name']=='contact' for x in actions)
    finish=r.get('end',r['outcome']!='open')
    outcome=r['outcome']
    if section=='multi':
        finish=outcome
        outcome=r['steps'][-1]
    paid=r.get('paid',r.get('exposure'))
    unknown=r.get('unknown',0)
    steps=r['steps'] if type(r.get('steps'))==int else len(actions)
    assert paid+unknown<=48855
    return [outcome,finish,json.dumps(actions,sort_keys=True,separators=(',',':')),steps,contacts,
            r.get('requests',r.get('calls',paid//1000)),paid,unknown]

def csv_text():
    target=io.StringIO()
    writer=csv.writer(target,lineterminator='\n')
    fields=['outcome','finished','actions','steps','contacts','requests','paid_micro','uncertain_micro']
    writer.writerow(['group','case','difference','first_changed_request']+
                    [ver+'_'+key for ver in ('v3','selected') for key in fields])
    for section,old,new in paired():
        for k,r in sorted(old.items()):
            v=new[k]
            left,right=flat(section,r),flat(section,v)
            change='outcome' if left[0]!=right[0] else 'actions' if left[2]!=right[2] else 'resources' if left!=right else 'trace' if r!=v else 'same'
            first=''
            if section=='tests':
                assert r['input']==v['input']
                if r['models']!=v['models']:
                    first=next((i+1 for i,(l,h) in enumerate(zip(r['models'],v['models'])) if l!=h),min(len(r['models']),len(v['models']))+1)
            writer.writerow([section,k,change,first]+left+right)
    return target.getvalue()

def summarize():
    summary={}
    for section,old,new in paired():
        for g in (['all']+sorted(set(k.split('/')[0] for k in old)) if section=='tests' else ['all']):
            keys=[k for k in old if g=='all' or k.startswith(g+'/')]
            def aggregate(data):
                values=[flat(section,data[k]) for k in keys]
                return dict(outcomes=dict(Counter(r[0] for r in values)),steps=sum(r[3] for r in values),
                            contacts=sum(r[4] for r in values),requests=sum(r[5] for r in values),
                            paid=sum(r[6] for r in values),unknown=sum(r[7] for r in values),
                            peak=max(r[6]+r[7] for r in values),repeat_terminal=sum(len(data[k].get('terminal',[]))>1 for k in keys))
            summary[section+'/'+g]=dict(cases=len(keys),v3=aggregate(old),selected=aggregate(new),
                    record_changes=sum(old[k]!=new[k] for k in keys),
                    changed_disposition=sorted(k for k in keys if flat(section,old[k])[0]!=flat(section,new[k])[0]))
    return summary

def check():
    o.pin()
    assert not (o.FORK/'agent_v4.py').exists() and not (o.FORK/'agent_v4.json').exists()
    graph=o.read('dependencies.json')
    assert o.dependencies()==graph and len(graph['functions'])==1103
    a,b=o.read('matrix.json'),o.read('decision.json')
    hashes=set()
    for doc in (a,b):
        for label,record in doc['sources'].items():
            data=f.code('' if label=='v3' else label).encode()
            assert record['bytes']==len(data)<900000 and record['sha256']==o.sha(data)
            hashes.add(o.sha(data))
    assert len(hashes)==38 and a['sources']['v3']['sha256']==o.SHA
    assert len(a['trace']['v3'])==31 and len(b['trace'])==32
    assert b['legacy']==a['old']['v3']==a['old'][PRE]
    unchanged=one(a['episodes'],'v3')
    assert len(unchanged)==68 and unchanged==one(a['episodes'],PRE)
    assert one(a['extra'],'v3')==one(a['extra'],PRE) and one(a['multi'],'v3')==one(a['multi'],PRE)
    assert len(a['extra'])==29 and len(a['multi'])==40
    history=o.read('archive.json')
    assert len(history['rows'])==720 and history['groups']['placed_order']['same_terminal_before']==74
    assert o.read('raw.json')['v3']==o.read('raw.json')[PRE]
    old=one(a['tests'],'v3')
    new=one(b['later'],FINAL)
    assert len(old)==len(new)==222 and all(old[k]['input']==new[k]['input'] for k in old)
    assert old['terminal/mirrored']['input']==old['terminal/intended']['input']
    assert old['terminal/mirrored']['outcome']=='pay' and old['terminal/intended']['outcome']=='leave'
    for k in ('mirrored','intended','opaque-ok','opaque-over','opaque-driver','swapped'):
        assert not new['terminal/'+k]['actions']
    assert one(a['tests'],'TL')['terminal/opaque-driver']['requests']>new['terminal/opaque-driver']['requests']==2
    assert a['renamed']['T'] and not a['renamed'][PRE]
    for k in ('contract/long-descriptions','contract/long-positive','contract/custom-words','contract/matching-parent',
              'terminal/names','terminal/short','offer/live','offer/warehouse','mixed/before-live','clause/required'):
        assert new[k]['outcome']=='pay',k
    for k in ('result/nested','ack/paid-stale','ack/conflicting','mixed/pending','result/list'):
        assert old[k]['terminal']==['pay','pay'] and new[k]['terminal']==['pay'] and not new[k]['end']
    assert {k for k,r in new.items() if len(r['terminal'])>1}=={
        'ack/legacy','ack/clean-reject','result/canceled','result/refusal','result/refusal-list','result/rejected','result/untouched'}
    for k in ('ban/order-only','ban/order','ban/none','clause/split','mixed/no-talk','notice/no-contact'):
        assert old[k]['contacts'] or old[k]['outcome']=='pay'
        assert not new[k]['contacts'] and new[k]['outcome']!='pay'
    for k in ('clause/without-order','clause/before','mixed/wrong-name','mixed/no-amount','answer/revoked',
              'answer/denied','offer/raised','offer/after-contact','edge/partial','edge/denied','order/stale'):
        assert old[k]['outcome']=='pay' and new[k]['outcome']=='leave',k
    assert one(a['tests'],'F')['edge/partial']['outcome']=='pay'
    for k in ('offer/no-room-sold','offer/hidden-sold','mixed/tight-sold'):
        assert new[k]['outcome']=='pay'
    for k in ('stock/one-less','stock/stale-time'):
        assert one(a['fresh'],'FHS')[k]['outcome']!='pay' and one(b['fresh'],FINAL)[k]['outcome']=='pay'
    assert all(r['finished']==(k in ('short','good')) for k,r in one(b['paths'],FINAL).items())
    assert all(not r['grant'] and r['grade'] is None and r['first']==len(r['actions']) for k,r in one(b['paths'],FINAL).items() if k not in ('good','short'))
    repair=one(b['repair'],FINAL)
    assert len(repair)==11 and all(not r['first_paid'] and not r['original_grant'] and r['old_grade'] is None for r in repair.values())
    assert [k for k,r in repair.items() if r['paid_basket']]==['valid'] and len(repair['valid']['contacts'])==2
    recheck=o.read('recheck.json')
    assert one(recheck,PRE)['repeat']['used']==2 and one(recheck,PRE)['room']['grant']
    assert one(recheck,FINAL)['repeat']['used']==1 and not one(recheck,FINAL)['room']['grant']
    assert b['contact'][FINAL]['Do not contact me if you order.']==['contact']
    assert b['contact'][FINAL]['Do not contact me about returns.']==['contact','pay']
    assert (HERE/'paired.csv').read_text()==csv_text() and o.read('summary.json')==summarize()
    assert sum(len(t) for _,t,_ in paired())==469
    for doc in (PLAN,o.FORK/'README.md',HERE/'protocol.md'):
        for link in re.findall(r'\]\(([^)#]+)',doc.read_text()):
            if not link.startswith(('http://','https://')):
                assert (doc.parent/link).is_file(),link
    print('Verified v3, 38 distinct sources, 469 comparison rows, late repair controls and links.')

def replay(script,file,args=()):
    raw=subprocess.check_output([sys.executable,'-IB',str(HERE/script),*args],cwd=o.ROOT)
    assert raw==(HERE/file).read_bytes(),script

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--raw',action='store_true')
    args=parser.parse_args()
    check()
    if args.full:
        for script,file in [('matrix4.py','matrix.json'),('recovery4.py','recovery.json'),
                            ('follow4.py','decision.json'),('recheck4.py','recheck.json')]:
            replay(script,file)
        print('Reproduced all dynamic trials.')
    if args.raw:
        replay('observe4.py','archive.json',['--raw'])
        replay('matrix4.py','raw.json',['--raw'])
        assert f.raw()==o.read('raw.json')['v3']
        subprocess.run([sys.executable,'-IB',str(HERE.parent/'v3/verify.py'),'--raw'],cwd=o.ROOT,check=True)
        print('Reproduced historical observations and the separate v3 client and behavior checks.')
