"""Check the delivery type through agent_main before choosing a closing rule."""
from collections import Counter
import dis
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import digest, replace, v
import closing as c

fresh = c.api['fresh']
SAMPLES = {
    'boolean': ({'delivered': True}, True),
    'acknowledgment': ({'reply': 'Thank you!'}, True),
    'failure': ({'delivered': False}, False),
    'number': ({'delivered': 1}, False),
    'float': ({'delivered': 1.0}, False),
    'zero': ({'delivered': 0}, False),
    'text': ({'delivered': 'true'}, False),
    'missing': ({}, False),
    'unknown': ({'delivered': None}, False),
    'mixed': ({'delivered': True, 'status': 'failed'}, False),
    'conflict': ({'delivered': False, 'reply': 'OK.'}, False),
    'nested': ({'delivered': [True]}, False),
}


class ClosingShop(fresh.Shop):
    def respond(self, path, body):
        result = super().respond(path, body)
        if path == '/environment/call' and self.steps[-1] == self.roles['ask']:
            result.data['observation'] = self.answer if len(self.messages) == 1 else self.receipt
        if path == '/inference/chat/completions':
            prompt = body['messages'][0]['content']
            if isinstance(prompt, list):
                prompt = ''.join(v['text'] for v in prompt)
            msg = result.data['choices'][0]['message']
            if prompt.startswith(self.a.BRIEF):
                msg['content'] = json.dumps(dict(json.loads(msg['content']), messages=2))
            if prompt.partition('STEPS DUE NOW:')[2].strip().startswith('- '+c.STEP):
                msg['content'] = 'Could not decide.'
        return result


def episode(a, receipt, limit):
    fresh.reset(a)
    duty = c.api['DUTY'] + [dict(step=c.STEP, when='end', messages=1, reply=False)]
    directive = c.api['DIRECTIVE']+' '+c.STEP+' You may send two messages.'
    s = ClosingShop(a, directive, duty, dict(reply=c.e.YES, answer=c.e.NO), limit)
    s.receipt = receipt
    check = fresh.check
    check.OfflineProxy.case = s
    tools = [check.tool('pay_now'), check.tool('set_bag',qty='integer',sku='string'),
             check.tool('skip_sale'), check.tool('contact_shopper',message='string')]
    view = dict(query='Buy one vase. '+directive, max_steps=limit, tools=tools, opening=dict(results=[s.product]))
    trace = a.agent_main(dict(environment=dict(binding={},policy_view=view)))
    assert not any('crash' in t['kind'] or 'fault' in t['kind'] for t in trace)
    end, = [t for t in trace if t['kind'] == 'end']
    assert len(s.steps) <= limit and len(s.messages) <= 2 and not end['overrun']
    assert s.messages in ([c.api['QUESTION']], [c.api['QUESTION'], c.NOTE])
    return dict(actions=s.steps, messages=s.messages, requests=s.calls, finished=end['finished'],
                order='pay_now' in s.steps, decline='skip_sale' in s.steps)


def trace(a, call):
    marks = {}
    evidence, stopped, gate = a.Heron.message_evidence, a.Heron.stopped, a.Heron.check_duties
    for func, op, arg, key in [(evidence,'STORE_ATTR','cancel_at','cancel'),
                               (stopped,'LOAD_CONST','cancel_at','stop_read'),
                               (evidence,'STORE_ATTR','received','delivery_check'),
                               (gate,'LOAD_ATTR','received','delivery_read'),
                               (gate,'LOAD_CONST',(1,'',c.NOTE),'notice')]:
        offset, = [i.offset for i in dis.get_instructions(func) if i.opname == op and i.argval == arg]
        marks[func.__code__, offset] = key
    read_at, = [offset for (_,offset),key in marks.items() if key == 'delivery_read']
    proof = next(i for i in dis.get_instructions(gate) if i.offset > read_at and i.argval == 'proven')
    marks[gate.__code__, proof.offset] = 'proof'
    counts = Counter()
    codes = {code for code, _ in marks}
    mon = sys.monitoring
    event, tool = mon.events.INSTRUCTION, mon.COVERAGE_ID

    def mark(code, offset):
        key = marks.get((code, offset))
        if key:
            counts[key] += 1

    mon.use_tool_id(tool, 'v5 closing')
    try:
        mon.register_callback(tool, event, mark)
        for code in codes:
            mon.set_local_events(tool, code, event)
        result = call()
    finally:
        for code in codes:
            mon.set_local_events(tool, code, 0)
        mon.register_callback(tool, event, None)
        mon.free_tool_id(tool)
    return result, dict(counts)


def examine(path, arm):
    a = c.e.load(path)
    assert Path(a.__file__).samefile(path)
    cases = {}
    for label, (obs, expect) in SAMPLES.items():
        for limit in (3, 9):
            def run():
                return episode(a, obs, limit)
            row, hits = trace(a, run) if arm in ('LWGV', 'strict') else (run(), {})
            expected = limit > 3 and expect
            ok = not row['order'] and row['decline'] == row['finished'] == expected
            if hits:
                assert hits['cancel'] == 1 and hits['stop_read'] > 0
                assert hits.get('proof', 0) == int(row['decline'])
            cases[f'{label}/{limit}'] = dict(row, passed=ok, hits=hits)
    controls = c.run(a)
    return dict(sha256=a.source_digest, bytes=path.stat().st_size, closing_digest=digest(controls),
                cases=len(cases), passed=sum(r['passed'] for r in cases.values()),
                purchases=sum(r['order'] for r in cases.values()),
                ended=sum(r['finished'] for r in cases.values()),
                misses=[k for k,r in cases.items() if not r['passed']], rows=cases)


def compare():
    v.e.TMP.mkdir(exist_ok=True, parents=True)
    raw = v.trial('LWGV')
    arms = dict(v4=v.control(), EWG=v.trial('EWG'), LWGV=raw,
                loose=replace(raw, "isinstance(obs,dict) and obs.get('delivered') is True"),
                strict=replace(raw))
    result = {}
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as folder:
        for arm, text in arms.items():
            path = Path(folder)/(arm+'.py')
            path.write_text(text)
            result[arm] = examine(path, arm)
    return result


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(compare(), sort_keys=True, indent=2))
