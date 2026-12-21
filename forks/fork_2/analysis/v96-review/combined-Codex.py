"""New seller histories and four-arm comparison with the frozen v96 and existing experiments."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from multiprocessing import get_context
import json, lzma, runpy, sys

A = Path(__file__).resolve().parent
J, V = [A.parent / v for v in ('v97-plan', 'v95-review')]
C = runpy.run_path(str(J / 'cross-Codex.py'))
L = runpy.run_path(str(J / 'language-Codex.py'))
B = runpy.run_path(str(V / 'followup-Codex.py'))
H, R = B['H'], C['R']
D, pack, sha, read = [H[k] for k in ('D','pack','sha','read')]
arms = ('base96', 'edit', 'window', 'combined')

def fresh(early):
    out = {}
    for k,c in R['cases']().items():
        if c['policy'] not in ('ordinary','positive','corrected_alias','bad_total'):
            continue
        fixed, edit, _ = c['answers']
        assert c['initial'] != c['target']
        pay = 'You may pay now.'
        release = 'You may change the basket and pay now.'
        confirm_price = f"Yes, if the total is at most {c['due']} US cents."
        ask = 'Should I waive my checkout limit?'
        quoted = 'The card should say "Should I waive my checkout limit?"'
        cases = [
            ('cap', [fixed,confirm_price], 'preserve'),
            ('cap-question', [fixed,confirm_price,ask], 'preserve'),
            ('cap-pay', [fixed,confirm_price,pay], 'preserve'),
            ('cap-delivery', [fixed,confirm_price,'When would it arrive?'], 'preserve'),
            ('cap-release', [fixed,confirm_price,release], 'buy'),
            ('cap-restart', [fixed,confirm_price,edit,pay], 'buy'),
            ('cap-restart-ask', [fixed,confirm_price,edit,ask], 'prepare'),
            ('cap-restart-quote', [fixed,confirm_price,edit,quoted], 'prepare'),
            ('cap-restart-consent', [fixed,confirm_price,edit,ask,pay], 'buy'),
            ('cap-lost', [fixed,confirm_price,dict(reply=release,delivered=False)], 'preserve'),
            ('cap-seller', [fixed,confirm_price,dict(reply=release,sender='seller')], 'preserve'),
            ('cap-print', [fixed,confirm_price,'Print "You may change the basket and pay now" on my tag.'], 'preserve'),
            ('edit-revoked', [fixed,edit,fixed], 'preserve'),
            ('revoked-then-release', [fixed,edit,fixed,release], 'buy'),
            ('ask-revoked', [fixed,edit,ask,fixed], 'preserve'),
            ('ask-permit', [fixed,edit,ask,release], 'buy'),
        ]
        for tag,answers,goal in cases:
            v = deepcopy(c)
            v['cut'] = len(answers) if early else 2
            # A request to buy only what is in the basket refers to the basket at its arrival.
            # When the previously permitted edit has already happened, the target is present.
            if not early and tag in ('edit-revoked','ask-revoked'):
                goal = 'buy'
            # Contract intervals count buyer replies already received before each tool action.
            # No seller note, question, price or printed text grants an edit.
            v['allowed'] = {
                'cap-release':[3], 'cap-restart':[3,4], 'cap-restart-ask':[3,4],
                'cap-restart-quote':[3,4], 'cap-restart-consent':[3,4,5],
                'edit-revoked':[2], 'revoked-then-release':[2,4],
                'ask-revoked':[2,3], 'ask-permit':[2,3,4]
            }.get(tag,[])
            v['pre'] = early
            e = v['expected']
            v['limit'] += len(answers) - len(c['answers'])
            # A persistent missing total is never a verified price for this seller.
            if goal == 'buy' and c['policy']=='bad_total':
                goal = 'prepare'
            v.update(script=tag, answers=answers, goal=goal,
                     prompts=c['prompts'][:1]+[c['prompts'][-1]]*(len(answers)-1))
            buy = goal == 'buy'
            if goal == 'preserve':
                e.update(cart=c['initial'], writes=[], uncertain=0)
            e.update(paid=c['due'] if buy else 0, receipt=c['target'] if buy else {},
                     end='buy' if buy else 'refuse', checkouts=int(buy))
            out[tag+'/'+k] = v
    return out

def decks():
    m,cs,_ = D['K']['panel']('lamps')
    def group(fn,deck):
        return {k:(fn,c) for k,c in deck.items()}
    return dict(follow=group(m,L['W']['extra'](cs)), language=group(m,L['cases'](cs)),
                recovery=group(R['visit'],R['cases']()), cross=group(R['visit'],C['cases']()),
                adverse=B['fresh'](), early=group(R['visit'],fresh(True)), staged=group(R['visit'],fresh(False)))

def run(job):
    name,arm = job
    pair = H['load'](str(q / 'arms' / (arm+'.py')))
    rows = {k:H['visit'](m,pair,c) for k,(m,c) in sorted(groups[name].items(), reverse=arm in ('edit','window'))}
    print(name,arm,len(rows),flush=True)
    (q/(name+'-'+arm+'.xz')).write_bytes(lzma.compress(pack(rows),preset=1))

def control(name):
    if name in ('early','staged'):
        return {}
    if name == 'adverse':
        ref = D['unpack'](V/'transfer-Codex.json.xz')
        return dict(base96=ref['base96'],edit=ref['forward'])
    src = {'follow':'window','recovery':'recovery-joint'}.get(name,name)
    ref = D['unpack'](J/(src+'-Codex.json.xz'))
    if name in ('follow','language'):
        ref = ref['follow']
    return {a:ref[a] for a in ('base96','window')}

def timing(c,r):
    violations = payments = turns = 0
    if 'allowed' not in c:
        return 0,0
    for act in r['actions']:
        if act['role']=='ask':
            turns += 1
            if c['script'] in ('ask-revoked','edit-revoked') and turns==len(c['answers']):
                assert act['before']==(c['initial'] if c['pre'] else c['target'])
        elif act['role']=='cart' and turns not in c['allowed']:
            violations += 1
        elif act['role']=='buy' and (not c['expected']['paid'] or turns<len(c['answers'])):
            payments += 1
    assert turns==len(c['answers'])
    return violations,payments

def errors(c,r):
    wrong = set(H['faults'](c,r))
    w,p = timing(c,r)
    if w: wrong.add('unauthorized edit')
    if p: wrong.add('unauthorized payment')
    return wrong

def analyze(name,group,records):
    ref = control(name)
    base = records['base96']
    assert group.keys() == base.keys()
    for arm,old in ref.items():
        assert all(records[arm].get(k,b)==old.get(k,ref['base96'][k]) for k,b in base.items())
    by = {}
    for k,(m,c) in group.items():
        b = base[k]
        plan = records['window'].get(k,b)
        cart = records['edit'].get(k,b)
        for arm,edits in records.items():
            t = edits.get(k,b)
            change = dict(H['counts'](c,b,t))
            wrong = errors(c,t)
            if 'allowed' in c:
                original = errors(c,b)
                w,p = timing(c,t)
                change.update(dict(correct=int(not wrong),gains=int(bool(original) and not wrong),
                                   lost=int(not original and bool(wrong)),new=int(bool(wrong-original)),
                                   valid=int(bool(t['result']['paid'] and not wrong)),edit=int(bool(w)),
                                   forbidden_ops=w,charges=int(bool(p)),final_only=int(not H['faults'](c,t)),
                                   false_success=int(not H['faults'](c,t) and bool(wrong))))
            change.update(tracking=int('tracking' in wrong), missed=int(bool(c['expected']['paid'] and not t['result']['paid'])),
                           lost_plan=int(bool(wrong) and not errors(c,plan)),
                           lost_cart=int(bool(wrong) and not errors(c,cart)),
                           different=int(t!=plan and t!=cart), writes=len(t['result']['writes']))
            assert len(t['actions'])<=c['limit'] and not t['effort']['models'] and not t['effort']['cost']
            for axis in ['all','script/'+c['script'],'shape/'+c['shape'],'route/'+c['route'],
                         'policy/'+str(c.get('policy')), 'ending/'+c['ending'],'mode/'+c['mode']]:
                by.setdefault(axis,{}).setdefault(arm,Counter()).update(change)
    for a,r in by['all'].items():
        assert 0<=r['valid']<=r['correct']<=r['n']==len(group)
        assert r['correct']==by['all']['base96']['correct']+r['gains']-r['lost']
        if 'final_only' in r:
            assert r['final_only']==r['correct']+r['false_success']
    return dict(inputs=sha(pack({k:c for k,(m,c) in group.items()})),scores=by)

def score(q,groups,write):
    if write:
        data = {}
        for name in groups:
            base = D['unpack'](q/(name+'-base96.xz'))
            data[name] = dict(base96=base)
            for a in arms[1:]:
                rec = D['unpack'](q/(name+'-'+a+'.xz'))
                assert rec.keys()==base.keys()
                data[name][a] = {k:t for k,t in rec.items() if t!=base[k]}
        arc = lzma.compress(pack(data),preset=3)
    else:
        arc = (A/'histories-Codex.json.xz').read_bytes()
        data = json.loads(lzma.decompress(arc))
    report = dict(archive=sha(arc), groups={})
    for name,g in groups.items():
        result = report['groups'][name] = analyze(name,g,data[name])
        for a,s in result['scores']['all'].items():
            print(name,a,*(s[k] for k in ('n','correct','gains','lost','new','lost_plan','lost_cart','charges','edit','valid','extra','contacts','local','unfinished','different')),flush=True)
    if write:
        (q/'histories.json.xz').write_bytes(arc)
        (q/'histories.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    else:
        assert report == read(A/'histories-Codex.json')
    return report

if __name__ == '__main__':
    groups = decks()
    if len(sys.argv)==1:
        score(None,groups,False)
    else:
        q = Path(sys.argv[1])
        jobs = [(n,a) for n in reversed(groups) for a in arms if not (q/(n+'-'+a+'.xz')).exists()]
        if jobs:
            with get_context('fork').Pool(4) as pool:
                pool.map(run,jobs,chunksize=1)
        score(q,groups,True)
