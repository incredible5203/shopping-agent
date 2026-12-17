"""Read-only fork_4 planning experiment. Run with python3 -IB spend_probe.py forks/fork_4."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

F = Path(__file__).resolve().parents[2]
if __name__ == '__main__' and len(sys.argv)>1:
    assert Path(sys.argv[1]).resolve()==F
J = F/'analysis/v1-build'
sys.path[:0] = [str(J), str(J/'independent')]
import orders
import episodes
import interactions
import review

check = orders.check
ASK = 'May I order this mug for 9 USD?'
PIN = '1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'


class Rescue(check.Scenario):
    """Supply a successful direct question, edit, ordinary gate, or retry after two unavailable models."""
    def __init__(self, mode):
        super().__init__('yes')
        self.variant = mode
        self.calls = Counter()

    def respond(self, path, body):
        if path=='/environment/call' and body['action']['name']=='set_quantity':
            args = body['action']['args']
            assert args == dict(sku=check.SKU,qty=1)
            self.actions.append('set_quantity')
            return SimpleNamespace(error=None,data=dict(step=body['step'],finished=False,
                observation=dict(ok=True,cart=[args])))
        if path=='/environment/call':
            return super().respond(path,body)
        assert path=='/inference/chat/completions'
        prompt = body['messages'][0]['content']
        if isinstance(prompt,list):
            prompt = ''.join(v['text'] for v in prompt)
        msg = dict(content='{}')
        if 'STEPS DUE NOW:' in prompt:
            self.calls['gate'] += 1
            if self.variant=='transient' and self.calls['gate']<=2:
                return SimpleNamespace(error=dict(status=403,body='invalid model'),data=None)
            if (self.variant=='gate_after_change' and 'set_quantity' in self.actions
                    or self.variant in ('transient','ask')):
                msg = dict(content=json.dumps(dict(call=dict(tool='ask',args=dict(message=ASK)))))
        elif body.get('tools'):
            self.calls['loop'] += 1
            if self.variant=='enum_recovery' and self.calls['loop']==2:
                msg = dict(tool_calls=[dict(id='direct', type='function',
                    function=dict(name='ask',arguments=json.dumps(dict(message=ASK))))])
            if self.variant=='gate_after_change' and self.calls['loop']==1:
                msg = dict(tool_calls=[dict(id='edit',type='function',function=dict(name='set_quantity',
                    arguments=json.dumps(dict(sku=check.SKU,qty=1))))])
        else:
            self.calls['other'] += 1
        return SimpleNamespace(error=None,data=dict(choices=[dict(message=msg)], usage=dict(cost=0.00015)))


def recover(agent, mode, left):
    world = Rescue(mode)
    q = check.setup(agent,world,left,1,True)
    q.chat = [dict(role='user',content='Buy one mug. Get my explicit approval before ordering.')]
    q.asked = True
    q.keep_messages()
    if mode=='enum_recovery':
        q.schemas['ask']['properties']['message']['enum'] = [ASK]
    q.end_episode()
    assert q.finished and not any('crash' in t['kind'] for t in q.trace)
    assert 'checkout' not in world.actions or world.actions[-2:]==['ask','checkout']
    return dict(actions=world.actions, models=dict(world.calls))


def guard(q, agent):
    """Do not speculate about the first gate, actual responses, or legal alternatives."""
    if len(q.process)!=1 or not q.can_refuse() or q.consent or not q.basket_ok() or q.ready_to_ask():
        return False
    if len(q.items)!=1 or len(q.cart_lines)!=1 or q.env.ahead or q.env.kept:
        return False
    toolset = {q.roles.get(k) for k in ('ask','cart','buy','refuse')}
    if None in toolset or len(toolset)!=4 or set(q.schemas)!=toolset:
        return False
    if q.msg_used>=q.msg_limit:
        return True
    # Another cart change would use up a step needed for the question and checkout.
    if q.left()!=2 or q.msgs_free()>0 or q.message_args('x'*200) is None:
        return False
    ends = {q.roles['buy'],q.roles['refuse']}
    tools = [agent._dump(t['function']) for t in q.tools if t['function']['name'] not in ends]
    prompt = q.gate_prompt('order',list(q.due('order')),tools)
    cached = q.replies.get(('gate',prompt))
    if cached:
        result = json.loads(cached)
        return isinstance(result,dict) and not any(result.get(k) for k in ('call','needs','hold'))
    return q.last_bad_gate == prompt


def install(agent, variant, counts):
    original = agent.Heron.work
    def alternate(q, *args, **kwargs):
        # The trace marker observes the recovery boundary in this prototype only.
        if (q.trace and q.trace[-1]['kind']=='forced_buy_held' and q.trace[-1]['again']
                and any(q.permission(p['step']) for p in q.due('order'))):
            counts['entered'] += 1
            if variant=='blanket' or variant=='narrow' and guard(q,agent):
                counts['skipped'] += 1
                return
        return original(q,*args,**kwargs)
    agent.Heron.work = alternate


def panel(agent, counts):
    matrix = {}
    actions = []
    saved = []
    for line in (F/'analysis/v0-audit/purchase/observed.jsonl').read_text().splitlines():
        case = json.loads(line)
        if case['group']=='seeded':
            continue
        skips = counts['skipped']
        steps,trace,wire = orders.exercise(agent,case)
        end, = [r for r in trace if r['kind']=='end']
        assert end['finished'] and not any('crash' in r['kind'] for r in trace)
        rows, = [r['model'] for r in trace if r['kind']=='calls']
        assert wire==len(rows)
        if skips!=counts['skipped']:
            saved.append([case['mode'],case['continuation'],case['steps']])
        calls = matrix.setdefault(case['mode'],Counter())
        calls.update(r['call'] for r in rows)
        actions.append(steps)
    assert len(actions)==60
    total = sum(matrix.values(),Counter())
    trouble = sum((matrix[k] for k in ('missing','undone','error')),Counter())
    return dict(total=sum(total.values()),by_purpose=dict(sorted(total.items())),
                affected_18=sum(trouble.values()),affected_18_types=dict(sorted(trouble.items())),
                modes=matrix, skipped=saved),actions


def compare(variant):
    path = F/('agent_v0.py' if variant=='Hero' else 'dist/agent.py')
    a = orders.measure.agent = orders.load(path)
    assert a.source_digest==(check.SHA256 if variant=='Hero' else PIN)
    a.time = review.Clock()
    acc = Counter()
    if variant!='Hero':
        install(a,variant,acc)
    orders_data,actions = panel(a,acc)
    result = dict(orders=orders_data, order_action_sha256=sha256(json.dumps(actions).encode()).hexdigest())
    if variant=='Hero':
        return result
    renamed = episodes.run(a)
    result['renamed'] = dict(passes=sum(t['ok'] for t in renamed),models=sum(t['model_requests'] for t in renamed))
    assert all(t['ok'] for t in renamed)
    result['renamed']['action_sha256'] = sha256(json.dumps([t['actions'] for t in renamed]).encode()).hexdigest()
    result['recovery'] = {mode+'_'+str(left):recover(a,mode,left) for mode,left in
        [('enum_recovery',9),('gate_after_change',3),('gate_after_change',9),
         ('ask',2),('transient',2),('transient',9),('missing',2),('missing',3)]}
    result['interactions'] = sum(r['ok'] for r in interactions.test(a).values())
    result['independent_components'] = sum(r['ok'] for r in review.run(a))
    result['recovery_hook'] = dict(acc)
    return result


if __name__ == '__main__':
    data = {k:compare(k) for k in ('Hero','v1','blanket','narrow')}
    x,y = data['v1'],data['narrow']
    for k in ('order_action_sha256','interactions','independent_components'):
        assert x[k]==y[k]
    assert x['renamed']['action_sha256']==y['renamed']['action_sha256']
    assert all(x['recovery'][k]['actions']==v['actions'] for k,v in y['recovery'].items())
    assert all(x['recovery'][k]['actions'][-1]=='checkout' for k in ('enum_recovery_9','gate_after_change_3','transient_2','ask_2'))
    assert data['blanket']['recovery']['enum_recovery_9']['actions']==['decline']
    print(json.dumps(dict(source=PIN, baseline=check.SHA256, arms=data), indent=2))
