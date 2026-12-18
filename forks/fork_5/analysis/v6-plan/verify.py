"""Reproduce the v5 decision review without provider credentials or network calls."""
import csv, json, re, subprocess, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paid6 as p, matrix6, stress6 as checks, timeline6
from stress6 import o,d,t,b

def records(name):
    with (o.HERE/name).open() as f:return list(csv.DictReader(f))

def diff(left,right):
    if left==right:return ''
    return next((i for i,(l,r) in enumerate(zip(left,right),1) if l!=r),min(len(left),len(right))+1)

def paired():
    study=o.read('stress.json')
    old,new=[d.one(study['entry'],arm) for arm in ('v5',t.FINAL)]
    rows=[]
    for case in sorted(old):
        a,before=old[case],new[case]
        row=dict(test=case,input=a['input'],expect=checks.expected(case),first_changed_request=diff(a['models'],before['models']))
        assert a['input']==before['input']
        for tag,r in (('v5',a),('selected',before)):
            assert r['steps']==len(r['actions'])==len(r['observations'])<=8
            assert len(r['models'])==r['requests'] and r['paid']+r['unknown']<=48855
            assert len(r['contacts'])<=1 and r['end']==(r['outcome']!='open')
            assert r['terminal']==[a['name'] for a in r['actions'] if a['name'] in ('pay','leave')]
            assert len(r['terminal'])<=1
            row.update({tag+'_'+key:r[key] for key in ('outcome','end','steps','requests','paid','unknown')})
            row[tag+'_contacts']=' | '.join(r['contacts'])
            row[tag+'_actions']=' '.join(act['name'] for act in r['actions'])
            row[tag+'_expected']=int(checks.score(case,r))
        rows.append(row)
    return p.csv_text(rows)

def validate():
    pin=o.pin()
    assert not (o.FORK/'agent_v6.py').exists() and not (o.FORK/'agent_v6.json').exists()
    assert o.dependencies()==o.read('dependencies.json')
    for section in (p.run(),timeline6.run()):
        for k,v in section.items():assert v.encode()==(o.HERE/k).read_bytes(),k
    assert paired()==(o.HERE/'paired.csv').read_text()
    groups=o.read('paid.json')['groups']
    assert groups['all']['verdicts']==dict(correct_order=89,correct_decline=40,unfinished=270,false_decline=104,item_or_quantity=37)
    assert groups['all']['calls']==4897 and groups['all']['usd']=='4.997568750'
    assert groups['approved']['n']==72 and groups['approved']['product_only']==dict(correct_order=54,item_or_quantity=18)
    assert groups['approved']['final_question_ok']==groups['approved']['final_answer_ok']==0
    assert groups['item_or_quantity']['detail']['minimum_read']['first']==38
    assert groups['item_or_quantity']['detail']['reasons']==dict(missing=28,unequal=11)
    assert o.read('timing.json')['item_or_quantity']['before']==36
    stress=o.read('stress.json')
    branches=o.read('branches.json')
    assert stress['control']==pin and branches['pins']==p.pins()
    for arm,source in stress['sources'].items():
        raw=t.trial('' if arm=='v5' else arm).encode()
        assert len(raw)<900000 and source==dict(bytes=len(raw),sha256=o.sha(raw))
        if arm in branches['sources']:assert branches['sources'][arm]==source['sha256']
        for case,r in d.one(stress['entry'],arm).items():
            assert len(r['actions'])<=8 and r['paid']+r['unknown']<=48855
            assert r['end']==(r['outcome']!='open') and len(r['contacts'])<=1
    assert set(branches['sources'])<=set(stress['sources'])
    assert len(stress['sources'])==len(set(v['sha256'] for v in stress['sources'].values()))==36
    selected=stress['summary'][t.FINAL]
    assert selected['passed']==len(b.CASES)==89 and selected['repeat']==0 and not selected['losses']
    assert len(selected['gains'])==36
    assert 'exit/no' in stress['summary']['X']['losses'] and 'receipt/incomplete' in stress['summary']['Y']['losses']
    assert {k for k,r in d.one(stress['attribution'],t.FINAL).items() if r['finished']}=={'category','aisle','stated','department'}
    revisions=d.one(stress['revisions'],t.FINAL)
    assert {k for k,r in revisions.items() if r['finished']}=={'verified','last','renewed','repeated','repeat-question','same'}
    assert not any(revisions['back'][k] for k in ('receipt','told','same'))
    assert all(not revisions[k]['wire'] for k in ('timed','spent','ban','silent'))
    paid={r['task']:r for r in records('paid.csv')}
    projected=records('projection.csv')
    assert len(projected)==len(paid)==540 and set(paid)=={r['task'] for r in projected}
    for r in projected:
        assert r['v5_observed']==r['v5_observed_swap']=='stopped' and r['v5_plain']=='ready'
        assert r['T_observed']==r['T_observed_swap']==r['T_plain']==r['T_plain_swap']=='ready'
        result=r[t.FINAL+'_basket']
        if r['verdict']=='correct_order':assert result=='clear'
        if r['verdict']=='item_or_quantity':assert result=='unverified exact property'
        if result=='clear':assert paid[r['task']]['product_only']=='correct_order'
    assert sum(r['verdict']=='correct_order' and r['TEQA_basket']!='clear' for r in projected)==2
    assert sum(r['verdict']=='item_or_quantity' and r['EZ_basket']=='clear' for r in projected)==31
    assert sum('r' in r[t.FINAL+'_receipt'] for r in projected)==64
    data=records('branches.csv')
    base={(r['task'],r['proposal']) for r in data if r['arm']=='v5'}
    assert len(base)==1079
    for name,group in branches['groups'].items():
        rows=[r for r in data if r['arm']==name]
        assert len(rows)==len(base) and {(r['task'],r['proposal']) for r in rows}==base
        assert Counter(r['result'] for r in rows)==group['all']['verdicts']
        for r in rows:
            assert len(r['actions'].split())==int(r['steps'])<=55 and int(r['messages'])<=3
            assert len(r['requests'].split())==int(r['calls']) and int(r['paid'])<=48855
            if name==t.FINAL:
                assert r['finish'] in ('order','decline')
                if r['proposal']=='eligible':assert r['result'] in ('correct_order','correct_decline')
                else:assert r['finish']=='decline'
                if r['finish']=='order':
                    if r['mode'] in ('basket_ask','ask'):assert r['asked']=='1'
                    if r['mode'] in ('approve','basket_ask'):assert r['consent']=='1'
    assert branches['groups']['TQA']['conflict']['verdicts']['item_or_quantity']==471
    compare=o.read('comparison.json')
    old=o.read('preserve.json')
    assert compare['control']==old['control']==pin and compare['trial']==t.FINAL
    assert compare['sha256']==old['trial']==stress['sources'][t.FINAL]['sha256']
    assert compare['bytes']<900000 and not compare['new_matches'] and compare['peers']==452
    assert old['matched']==184 and old['preserved']==o.read('../v5/checks.json')['preserved']
    assert not any(r.get('differs') for r in old['preserved'].values())
    for md in (o.HERE/'README.md',o.FORK/'README.md',o.FORK/'update-plan-agent-v6-Codex-2026-12-18.md'):
        for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
            if not link.startswith('https://'):assert (md.parent/link).is_file(),link

def full():
    for name in ('test_panel.py','audit.py'):
        subprocess.run([sys.executable,'-IB',str(p.PANEL/name)],cwd=p.PANEL,check=True)
    for name,expected in [('stress6.py','stress.json'),('preserve6.py','preserve.json'),('compare6.py','comparison.json')]:
        result=subprocess.check_output([sys.executable,'-IB',str(o.HERE/name)],cwd=o.ROOT)
        assert result==(o.HERE/expected).read_bytes(),name
        print('Reproduced',expected,flush=True)
    for key,text in matrix6.study().items():
        assert text.encode()==(o.HERE/key).read_bytes(),key
        print('Reproduced',key,flush=True)

if __name__=='__main__':
    assert __debug__
    validate()
    if '--full' in sys.argv:full()
    print('Verified v5 paid action evidence, independent controls and v6 scope',t.FINAL)
