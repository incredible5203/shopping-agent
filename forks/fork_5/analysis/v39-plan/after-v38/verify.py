"""Verify the frozen purchase replay, question tests and candidate comparisons offline."""
from pathlib import Path
import sys, csv, lzma, json, hashlib, io
from collections import Counter, defaultdict
import ast,types
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import HERE, base, trial
import check as older
assert __debug__
V=HERE.parents[1]/'v38-plan'
def rows(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def read(p):return json.loads(lzma.decompress(p.read_bytes()))
def control(group):
    file=V/'data/XWPG'/(group+'.json.xz') if group.endswith('38') else V/'cross'/(group+'-XWPG.json.xz')
    return read(file)
def purchases():
    data=rows('purchase.csv')
    controls={g:control(g) for g in {r['group'] for r in data}}
    summary=Counter()
    assert len(data)==len({(r['group'],r['case']) for r in data})==sum(map(len,controls.values()))==1680
    for r in data:
        g,k=r['group'],r['case']
        x=controls[g][k]
        assert x['result']==r['result'] and x['requests']==int(r['calls']) and x['steps']==int(r['steps'])
        assert x['terminal']==[r['terminal']] and x['unproven_payment']==bool(int(r['incomplete']))
        assert x['bad_contact']==bool(int(r['bad_contact'])) and x['bad_edit']==bool(int(r['bad_edit']))
        assert len(x['votes'])==int(r['votes']) and x['paid']<=48855
        assert set(r['incompatible'].split())==set(x['actual'])-set(x['compatible'])
        summary['calls']+=x['requests']
        summary['calls_40_or_more']+=x['requests']>=40
        summary[x['result']]+=1
        summary['incomplete_'+x['result']]+=int(r['incomplete'])
        summary['ranked_'+x['result']]+=int(r['ranked'])
        if x['result']=='miss':
            summary['declined_miss']+=x['declined']
            assert x['bad_edit']==x['bad_contact']==x['declined']
        if x['result']!='wrong':continue
        assert r['ranked']=='0' and r['bad_edit']=='1' and r['incompatible'] and r['first_action']=='insert'
        assert len(x['actual'])=={'one':1,'pair':2}[k.split('/')[4]]
        assert x['pages']==[0,1] and x['requests']<=10
        assert r['cart_blocks']=='0' and int(r['cart_checks'])==2+int(r['bad_contact'])
        assert r['late_checks']==' '.join(i+'=None' for i in r['incompatible'].split())
        assert not int(r['objection']) and r['votes']==r['proposal']==r['rechecks']
        assert bool(r['early_choice'])==(r['proposal']=='0')==(k.split('/')[3]=='4')
        assert bool(r['unknown'])==(int(r['probes'])>0)
        assert bool(r['early_conflicts'])==bool(r['direct'] or r['nested'])
        for key in ('unknown','direct','nested','early_choice','early_conflicts'):summary[key]+=bool(r[key])
        for key in ('votes','bad_contact','cart_checks'):summary[key]+=int(r[key])
        summary[k.split('/')[4]+'_'+str(len(r['incompatible'].split()))]+=1
    assert [summary[k] for k in ('correct','held','miss','wrong','calls','calls_40_or_more','declined_miss','incomplete_correct','incomplete_wrong')]==[604,576,84,416,16996,66,48,4,16]
    assert [summary[k] for k in ('unknown','direct','nested','early_conflicts','votes','bad_contact','one_1','pair_1','pair_2')]==[392,120,200,248,220,208,196,40,180]
    twins=defaultdict(Counter)
    for left,right in [('eligible','rival'),('cheap','hidden'),('active','activeHidden'),('scarce','scarceHidden'),
                       ('supplier','supplierHidden'),('placeholder','placeholderHidden'),('pending','pendingHidden'),('unavailable','unavailableHidden')]:
        table=controls['prices38' if left=='eligible' else 'limits38']
        for k,x in table.items():
            if not k.startswith(left+'/'):continue
            y=table[k.replace(left+'/',right+'/')]
            assert all(x[j]==y[j] for j in ('test_input','inventory','observations','models','actions','actual','fees','terminal','contacts'))
            assert (x['target_cart']==y['target_cart'])==(left=='eligible')
            twins[left][x['result']+' to '+y['result']]+=1
    assert sum(map(lambda x:sum(x.values()),twins.values()))==144
    return dict(counts=summary,twins=twins)
def questions():
    data=rows('scope.csv')
    def key(x):return tuple(x[j] for j in ('product','field','style','request','phrasing','requested_first','tolerant'))
    def index(a):return {key(x):x for x in data if x['arm']==a}
    baseline=index('B')
    witness=index('W')
    assert len(data)==2304 and len(baseline)==384
    metrics={}
    for arm in ('B','T','L','U','W','K'):
        test=index(arm)
        assert test.keys()==baseline.keys()
        panels={k:Counter() for k in ('single','compound','alias','all')}
        for k,x in baseline.items():
            y=test[k]
            assert x['contacts']==y['contacts']=='1' and int(y['steps'])<=30 and float(y['cost'])<=.048855
            assert y['end']=='order' and (y['amount'],y['grade']) in (('1200','0'),('2200','1'))
            assert (y['grade']=='1')==(y['observed']=='True')
            cat='single' if y['style'] in ('direct','indirect') else 'alias' if y['style'].startswith('alias-') else 'compound'
            if arm=='K':
                assert dict(y,arm='W')==witness[k]
                assert y['covered']=='True' and y['grade']>=x['grade']
                if cat!='single':assert dict(y,arm='B')==x
                else:assert y['grade']=='1' and 'color' not in y['question'] and y['field'] in y['question']
                if x['grade']=='1':assert y['lines']==x['lines']
            for row in (panels[cat],panels['all']):
                row.update(dict(cases=1,correct=int(y['grade']),gains=x['grade']<y['grade'],losses=x['grade']>y['grade'],
                    missing=y['covered']=='False',missing_on_success=y['covered']=='False' and y['grade']=='1',
                    changed=x['actions']!=y['actions'],steps=int(y['steps']),calls=int(y['calls'])))
        metrics[arm]=panels
    assert [metrics[a]['all']['losses'] for a in ('L','T','U','W')]==[96,132,48,0]
    assert metrics['W']['all']['correct']==216 and metrics['W']['all']['gains']==24
    return metrics
def transfers():
    stored=read(HERE/'panels.json.xz')
    assert set(stored)==set(older.read('summary.json')['panels'])|{'selection'}
    for k,rs in stored.items():
        assert [dict(x,arm='T') for x in rs]==older.column(k,'T'),k
        assert all(x['arm']=='K' for x in rs)
    assert sum(map(len,stored.values()))==541
    return {k:len(v) for k,v in stored.items()}
def diagnostics():
    data=read(HERE/'consumers.json.xz')
    groups={k.split('/')[1] for k in data}
    assert groups==set('stock38 names38 prices38 limits38 planner38 single double review'.split())
    baselines={g:control(g) for g in groups}
    summary={}
    for arm in ('R','E','C','REC','WREC'):
        panels=summary[arm]={}
        for g in sorted(groups):
            c=baselines[g]
            records=data[arm+'/'+g]
            assert c.keys()==records.keys()
            panel='focus' if g.endswith('38') else g
            result=panels.setdefault(panel,Counter())
            for k,y in records.items():
                x=c[k]
                assert y['before']==x['result'] and y['old']==x['actual']
                assert y['micro']<=48855 and len(y['terminal'])<=1 and y['steps']<=x['limit']
                assert ('different_wrong' in y['flags'])==(y['after']=='wrong' and y['old']!=y['new'])
                assert ('lost_correct' in y['flags'])==(x['result']=='correct' and y['after']!='correct')
                assert ('lost_held' in y['flags'])==(x['result']=='held' and y['after']!='held')
                assert y['delta']==[y[u]-x[v] for u,v in zip(('steps','calls','micro'),('steps','requests','paid'))]
                result.update(y['flags'])
                result.update(dict(cases=1,changed_actions=y['changed'],changed_request=bool(y['first']),
                    gained_correct=x['result']!='correct' and y['after']=='correct',
                    gained_held=x['result']!='held' and y['after']=='held',
                    wrong_to_miss=x['result']=='wrong' and y['after']=='miss',
                    incomplete_paid=y['unproven'],call_delta=y['delta'][1],step_delta=y['delta'][0]))
                result[y['after']]+=1
            if arm=='WREC':assert records==data['REC/'+g],g
        assert sum(r['cases'] for r in panels.values())==2560
    for a,expected in {'R':(688,576,332,84,56,0),'E':(696,592,312,80,60,522),
                       'C':(604,576,112,388,0,7684),'REC':(780,592,228,80,116,522)}.items():
        panel=summary[a]['focus']
        assert tuple(panel[k] for k in ('correct','held','wrong','miss','different_wrong','call_delta'))==expected
    assert summary['C']['focus']['wrong_to_miss']==304 and summary['E']['review']['different_wrong']==6
    return summary
def breakdown():
    # Buckets describe the fixture intervention. More than one mechanism may be active.
    boundary={
        'missing seller or detail with live stock':'active activeHidden scarce scarceHidden',
        'price, tie or an unresolved property':'cheap hidden tie tied pending pendingHidden',
        'ineligible price comparison, line or zero price':'lowStock lowOther wrongLine zeroCost',
        'opening stock or page shape':'decimal omitted partial stale',
        'conditional, superseded or soft seller':'conditional previous prefer',
        'supplier or placeholder evidence':'supplier supplierHidden placeholder placeholderHidden unavailable unavailableHidden'}
    tags={t:g for g,items in boundary.items() for t in items.split()}
    assert len(tags)==27
    data=read(HERE/'consumers.json.xz')
    table=defaultdict(Counter)
    for r in rows('purchase.csv'):
        g,k=r['group'],r['case']
        tag=k.split('/')[0]
        family=tags[tag] if g=='limits38' else g
        cell=table[g,family,tag]
        cell['cases']+=1
        cell[r['result']]+=1
        for key in ('incomplete','bad_edit','bad_contact','calls'):cell[key]+=int(r[key])
        if r['result']=='wrong':
            cell['unknown_probe']+=bool(r['unknown'])
            cell['prior_conflict']+=bool(r['early_conflicts'])
        for arm in ('R','E','C','REC'):
            y=data[arm+'/'+g][k]
            cell[arm+'_correct_gain']+=y['after']=='correct' and r['result']!='correct'
            cell[arm+'_changed_wrong']+='different_wrong' in y['flags']
            cell[arm+'_wrong_to_miss']+=r['result']=='wrong' and y['after']=='miss'
    fields='cases correct held wrong miss unknown_probe prior_conflict incomplete bad_edit bad_contact calls'.split()
    fields.extend(a+'_'+k for a in ('R','E','C','REC') for k in ('correct_gain','changed_wrong','wrong_to_miss'))
    assert len(table)==60
    buf=io.StringIO()
    out=csv.writer(buf,lineterminator='\n')
    out.writerow(['group','intervention','tag']+fields)
    for key,c in sorted(table.items()):out.writerow([*key,*(c[j] for j in fields)])
    dest=HERE/'breakdown.csv'
    if '--record' in sys.argv:dest.write_text(buf.getvalue())
    assert dest.read_text()==buf.getvalue()

def audit(arm):
    original=older.read
    def load(name):
        if name=='inherited-'+arm+'.json':return json.loads((HERE/name).read_bytes())
        return original(name)
    with patch.object(older,'read',load),patch.object(older,'trial',trial):
        result=older.audit(arm)
    assert '                ambiguous = len(keys) > 1' in trial(arm)
    if arm=='K':
        assert result==dict(groups=243,normalized=20,size=899891,sha256='c686c0e284d5e6ec22e0ad8b3a20d17622787b5041439a7946d5f1609f5bf152')
    return result
def layout():
    w,k=trial('W'),trial('K')
    assert ast.dump(ast.parse(k))==ast.dump(ast.parse(w))
    def compare(a,b):
        for field in ('co_code','co_flags','co_names','co_varnames','co_exceptiontable','co_freevars','co_cellvars',
                      'co_argcount','co_posonlyargcount','co_kwonlyargcount','co_nlocals','co_stacksize','co_name','co_qualname'):
            assert getattr(a,field)==getattr(b,field)
        assert len(a.co_consts)==len(b.co_consts)
        total=1
        for x,y in zip(a.co_consts,b.co_consts):
            if isinstance(x,types.CodeType):total+=compare(x,y)
            else:assert x==y and type(x)==type(y)
        return total
    units=compare(*(compile(src,'<agent>','exec',dont_inherit=True) for src in (w,k)))
    patch_bytes=len('\n                if ambiguous:\n                    self.field_terms[(owner, key)] = False'.encode())
    assert patch_bytes==89 and len(k.encode())+patch_bytes<900000<=len(w.encode())+patch_bytes
    failed=json.loads((HERE/'inherited-W.json').read_bytes())
    assert len(failed)==243 and 'independent' in failed['history']['error']
    assert all(v.get('equal') for j,v in failed.items() if j not in ('compare','history'))
    assert base.sha(w.encode())==failed['compare']['sha256']
    assert units==2011
    return dict(compiled_units=units,patch=patch_bytes,rejected=failed['compare']['sha256'],before=len(w.encode()),after=len(k.encode()))
def study():
    for path in HERE.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
    for path in sorted(HERE.glob('*.json.xz')):assert path.name in ('panels.json.xz','consumers.json.xz')
    assert older.study()==older.read('summary.json')['panels']
    breakdown()
    return dict(purchases=purchases(),questions=questions(),transfers=transfers(),consumer_tests=diagnostics(),
        inherited={a:audit(a) for a in ('U','K')},layout=layout(),digests={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.iterdir() if p.suffix in ('.csv','.xz')})
if __name__=='__main__':
    out=study()
    path=HERE/'summary.json'
    if '--record' in sys.argv:path.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==out
    print('Verified offline follow-up.',out['inherited']['K'])
