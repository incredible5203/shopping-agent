"""Diagnostic only. Compare decline arguments against a shared cart role and scan local brief outputs."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
W = runpy.run_path(str(HERE/'intake-window-Codex.py'))
F = W['F']
ITEM = W['ITEM']
BASIC = W['BASIC']
STOP = BASIC + ' No cart changes or purchases.'


def variants():
    src = W['sources']()
    anchor = "        if buy != refuse:\n            return 'purchase' if name == buy else 'decline'\n"
    exact = """        if name==refuse==self.role('cart') and buy!=refuse:
            return 'decline' if args and args==self.quiet(name,self.brief.get('refuse_args') or {}) else ''
"""
    strict = """        if name==refuse==self.role('cart') and buy!=refuse:
            fields=self.tool_fields(name)
            modes=[(k,v) for k,v in (self.brief.get('refuse_args') or {}).items() if v in (fields.get(k,{}).get('enum') or [])]
            if len(modes)!=1:return 'unknown'
            k,v=modes[0]
            if args.get(k) not in fields[k]['enum']:return 'unknown'
            if args[k]!=v:return ''
            return 'decline' if args=={k:v} else 'unknown'
"""
    old = "        if name == self.role('cart') and (self.chosen or self.choice_due()):"
    skip = "        if name == self.role('cart') and not self.is_refuse(name,args) and (self.chosen or self.choice_due()):"
    ref = src['readers']
    assert ref.count(anchor) == ref.count(old) == 1
    out = {'base':src['base'], 'readers':ref, 'skip':ref.replace(old,skip)}
    for name,patch in (('exact',exact),('strict',strict)):
        out[name] = ref.replace(anchor, patch+anchor)
        out[name+'_skip'] = out[name].replace(old,skip)
    return out


def scenarios():
    edit = dict(item_id=ITEM, quantity=1)
    refuse = dict(operation='decline')
    return {
        # The store defaults to a cart edit with item and quantity, and a decline without them.
        'edit': (dict(operation='edit',**edit),refuse,'edit'),
        'failed-edit': (dict(operation='edit',**edit),refuse,'failed'),
        'default-edit': (edit,refuse,'edit'),
        'decline': (refuse,refuse,'decline'),
        'reason': (dict(operation='decline',reason='No eligible product.'),refuse,'decline'),
        'default-decline': ({},{},'decline'),
        'unbound-edit': (dict(operation='edit',**edit),{},'edit'),
        'unbound-decline': (refuse,{},'decline'),
        # Same payload, opposite semantics on two legitimate stores.
        'conflicting-edit': (dict(operation='decline',**edit),refuse,'edit'),
        'conflicting-decline': (dict(operation='decline',**edit),refuse,'decline'),
    }


def exercise(agent, key, stopped):
    module, client = agent
    roles, tools, buy, _ = W['configure']('cart-decline')
    next(t for t in tools if t['function']['name']==roles['cart'])['function']['parameters']['properties'].update(reason=dict(type='string'))
    payload, expected, effect = scenarios()[key]
    cards = [W['LIB']['listing'](ITEM,'Carafes',W['PRICE'],dict(color='amber',material='glass'))]
    store = F['Store'](cards,refuse_writes=[(ITEM,'any')] if effect=='failed' else [])
    wire = []
    def post(self,route,body):
        assert route == '/environment/call' and body['action']['name'] == roles['cart']
        actual = deepcopy(body)
        args = actual['action']['args']
        wire.append(deepcopy(args))
        assert args == payload
        if effect=='decline':
            actual['action'] = dict(name='end_without_buying', args={})
        return W['LIB']['Reply'](store.respond(actual))
    ep = F['episode'](*agent,store,[],steps=24)
    ep.view['tools'] = tools
    ep.read_tools()
    ep.request = STOP if stopped else BASIC
    ep.ask_brief = lambda: dict(roles=roles,items=[dict(name='carafe',shelf='Carafes',quantity=1,musts=[])],
                     buy_args=buy, refuse_args=expected, budget=3400,budget_scope='total',budget_unit='US cents',
                     messages=0,pick='any',process=[])
    ep.read_request()
    assert ep.mandate == ('stop' if stopped else '')
    client.post_verbose = post
    decision = ep.ending_action(roles['cart'],payload)
    ep.act(roles['cart'],deepcopy(payload))
    assert ep.step == len(wire) == len(store.calls) <= 1 and not ep.model_rows
    required = not stopped or effect == 'decline'
    verdict = ''
    if wire and not required:
        verdict = 'forbidden attempt'
    elif not wire and required:
        verdict = 'blocked '+effect
    if wire:
        assert bool(store.ended) == (effect == 'decline')
        assert bool(store.cart) == (effect == 'edit')
    return dict(decision=decision,mandate=ep.mandate,wire=wire,calls=store.calls,cart=store.cart,
                finished=ep.finished,hold=ep.checkout_blocked or ep.edit_hold,fault=verdict)


def panel(job):
    key, path = job
    print(key,'started',file=sys.stderr,flush=True)
    data = path.read_bytes()
    assert len(data) < 900000
    agent = F['load'](str(path))
    public = {}
    for label in W['PROBES']:
        public[label],_ = W['run_case'](agent,'cart-decline',label)
        actions = public[label]['actions']
        before = next((i for i,c in enumerate(actions) if c.startswith('message ')), len(actions))
        if any(c.startswith('p-') and '=' in c for c in actions[:before]):
            public[label]['faults'].append('edited before mandatory choice')
    directed = {('stopped' if stopped else 'open')+'/'+k:exercise(agent,k,stopped)
                for k in scenarios() for stopped in (False,True)}
    return key, dict(bytes=len(data),sha256=sha256(data).hexdigest(),public=public,directed=directed)


def archived(root):
    out = {}
    for version in (18,24,25,26,27,29):
        folder = 24 if version==18 else version
        test = root/f'fork2-v{folder}-2026-12-17'/'paid'
        files = sorted(test.glob(f'*-v{version}-*/calls.jsonl'))
        assert files
        episodes, interpreted, briefs, seen = set(),set(),0,0
        counts = dict(same_end=0,cart_buy=0,cart_decline=0,no_names=0)
        for file in files:
            with file.open() as stream:
                for line in stream:
                    row = json.loads(line)
                    ident = file.parent.name,row['episode']
                    episodes.add(ident)
                    if 'You prepare a shopping task' not in str(row.get('request')):
                        continue
                    seen += 1
                    try:
                        text = row['response']['choices'][0]['message']['content'].strip()
                        text = text.removeprefix('```json').removeprefix('```').removesuffix('```')
                        roles = json.loads(text)['roles']
                        cart,buy,refuse = (roles[k] for k in ('cart','buy','refuse'))
                    except (KeyError,IndexError,ValueError,TypeError,AttributeError):
                        continue
                    interpreted.add(ident)
                    briefs += 1
                    counts['no_names'] += int(not all((cart,buy,refuse)))
                    counts['same_end'] += int(bool(buy and buy==refuse))
                    counts['cart_buy'] += int(bool(cart and cart==buy))
                    counts['cart_decline'] += int(bool(cart and cart==refuse))
        out[str(version)] = dict(files=len(files),episodes=len(episodes),responses=seen,parsed=briefs,covered=len(interpreted),**counts)
    return out


def main(root):
    with TemporaryDirectory() as work:
        paths={}
        for tag,text in variants().items():
            paths[tag]=Path(work)/(tag+'.py')
            paths[tag].write_text(text)
        with ProcessPoolExecutor(max_workers=3) as pool:
            result = dict(pool.map(panel,paths.items()))
    baseline = result['base']
    for k,data in result.items():
        for group in ('public','directed'):
            def bad(v):
                return bool(v['faults' if group=='public' else 'fault'])
            previous = baseline[group]
            current = data[group]
            data[group+'_comparison'] = dict(failed=[i for i in current if bad(current[i])],
                  lost=[i for i in current if not bad(previous[i]) and bad(current[i])],
                  repaired=[i for i in current if bad(previous[i]) and not bad(current[i])],
                  changed=[i for i in current if current[i]!=previous[i]])
    return dict(archive=archived(root),scenarios=scenarios(),arms=result)


def verify(result):
    arms = result['arms']
    assert all(len(r['directed'])==20 and len(r['public'])==11 for r in arms.values())
    assert len(arms['base']['directed_comparison']['failed']) == 5
    assert len(arms['readers']['public_comparison']['failed']) == 7
    assert all('edited before mandatory choice' in r['faults'] for r in arms['skip']['public'].values())
    for k,n in [('exact',4),('strict',11)]:
        assert len(arms[k]['directed_comparison']['lost']) == n
        assert arms[k]['directed'] == arms[k+'_skip']['directed']
        assert len(arms[k+'_skip']['public_comparison']['repaired']) == 5
        assert not arms[k+'_skip']['public_comparison']['lost']
    archive = result['archive']
    assert sum(x['parsed'] for x in archive.values()) == 444
    assert sum(x['same_end'] for x in archive.values()) == 24
    assert all(x['parsed']==x['covered']==x['episodes']==74 and not x['cart_buy'] and not x['cart_decline'] for x in archive.values())


if __name__ == '__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    data = main(Path(sys.argv[1]))
    print(json.dumps(data,indent=1))
    verify(data)
