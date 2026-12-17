"""Trace candidate entry, helper calls and exercised statements against v1 and its verified A refactoring."""
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / 'independent')]
import neutral
import lifecycle
import fresh
import orders
from review import Clock, ITEM, check, load, seed


def functions(source):
    index = {}
    for node in ast.parse(source).body:
        for member in node.body if isinstance(node, ast.ClassDef) else [node]:
            if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = (node.name + '.' if member is not node else '') + member.name
                assert name not in index, name
                index[name] = member
    return index


def headers(fn):
    """Match simple statements and compound headers separately by multiset."""
    if fn is None:
        return
    for node in ast.walk(fn):
        if node is fn or not isinstance(node, ast.stmt):
            continue
        attributes = []
        for field, part in ast.iter_fields(node):
            if field in ('body', 'orelse', 'finalbody', 'handlers'):
                continue
            values = part if isinstance(part, list) else [part]
            attributes.append((field, tuple(ast.dump(v) if isinstance(v, ast.AST) else v for v in values)))
        yield (type(node).__name__, tuple(attributes)), node.lineno


def inventory(source):
    baseline = neutral.original()
    refactor, _ = neutral.prepare(baseline)
    old, stage, now = map(functions, [baseline, refactor, source])
    categories = defaultdict(list)
    lines = defaultdict(set)
    for name in sorted(now):
        fn = now[name]
        if name in old and ast.dump(fn) == ast.dump(old[name]):
            continue
        a = stage.get(name)
        if a is None or ast.dump(a) != ast.dump(fn):
            group = 'after_A'
            counts = Counter(k for k, _ in headers(a))
            for key, line in headers(fn):
                if counts[key]:
                    counts[key] -= 1
                else:
                    lines[name].add(line)
        elif name not in old:
            group = 'A_helpers'
        else:
            calls = [node for node in ast.walk(fn) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
            uses_helper = any(call.func.id == '_soft_crash' or
                              (call.func.id == '_fits_kind' and len(call.args) == 2 and
                               getattr(call.args[1], 'value', None) == 'number') for call in calls)
            group = 'A_expression_reuse' if uses_helper else 'A_annotations'
        categories[group].append(name)
    return dict(reference_sha256=neutral.PIN, A_sha256=sha256(refactor.encode()).hexdigest(),
                added=sorted(now.keys()-old.keys()), removed=sorted(old.keys()-now.keys())), categories, lines


def witnesses(a):
    """Probe fallback formatting on a deliberate failure and refusal with a required explanation."""
    holder = SimpleNamespace(trace=[])

    @a._soft(False)
    def unavailable(self):
        raise ValueError('x' * 340)

    assert unavailable(holder) is False
    assert holder.trace == [dict(kind='soft_crash', where='unavailable', error=('ValueError: ' + 'x'*340)[:300])]
    a.time = Clock()
    a._PACE.at = 0
    q, store = seed(a, (), messages=0, steps=3)
    q.no_credit = True
    assert q.row_kind(ITEM, 'category') == 'mugs' and q.row_kind('missing', 'category') == ''
    q.schemas['decline'] = check.tool('decline', reason='string')['function']['parameters']
    q.decline_now('decline')
    assert q.finished and len(store.wire) == 1 and store.wire[0][0] == 'decline'
    assert store.wire[0][1].get('reason')
    return dict(fallback_chars=len(holder.trace[0]['error']), category=['mugs', ''], refusal=store.wire)


def late_contacts(a):
    """Two genuine contact duties. The receipt reply may revise the purchase."""
    permission = 'Get my permission before placing the order.'
    receipt = 'Ask if I want a paper receipt.'
    question = 'Would you like a paper receipt?'
    duties = [dict(step=s, when='order', messages=1, reply=True) for s in (permission, receipt)]

    class Late(fresh.Shop):
        reason = None

        def infer(self, body):
            proposal = super().infer(body)
            if 'process' in proposal:
                proposal['messages'] = 2
            elif 'steps' in proposal and self.messages:
                proposal['steps'] = [dict(step=p['step'], done=True, lines=[i+1])
                                     for i, p in enumerate(duties[:len(self.messages)])]
                if len(self.messages) == 1:
                    proposal['call'] = dict(tool=self.roles['ask'], args=dict(message=question))
            return proposal

        def respond(self, path, body):
            if path == '/environment/call' and body['action']['name'] == self.roles['cart']:
                args = body['action']['args']
                assert body['step'] == len(self.steps)+1
                assert args['sku'] == self.product['sku'] and args['qty'] in (1, 2)
                self.steps.append(self.roles['cart'])
                self.quantities.append(args['qty'])
                observation = dict(ok=True, cart=[args], total=self.product['price']*args['qty'], currency='USD')
                return SimpleNamespace(error=None, data=dict(step=body['step'], observation=observation, finished=False))
            if path == '/environment/call' and body['action']['name'] == self.roles['ask'] and self.messages:
                self.answer = self.followup
            if path == '/environment/call' and body['action']['name'] == self.roles['refuse']:
                self.reason = body['action']['args'].get('reason')
            return super().respond(path, body)

    rows = {}
    for label, reply in [('lower_limit', 'Yes. Also, I can only spend 8 USD now.'),
                         ('new_quantity', 'No paper, thanks. Please get two vases instead.'),
                         ('unchanged', 'No, email is fine.')]:
        fresh.reset(a)
        store = check.OfflineProxy.case = Late(a, permission+' Then '+receipt, duties, 'Yes, please place the order.', 6)
        store.followup = reply
        store.quantities = []
        tools = [check.tool('pay_now'), check.tool('set_bag', qty='integer', sku='string'),
                 check.tool('skip_sale', reason='string'), check.tool('contact_shopper', message='string')]
        view = dict(query='Buy one vase. '+store.directive+' You may send two messages.', max_steps=store.limit,
                    tools=tools, opening=dict(results=[store.product]))
        trace = a.agent_main(dict(environment=dict(binding={}, policy_view=view)))
        assert not any('crash' in t['kind'] or 'fault' in t['kind'] for t in trace)
        assert any(t['kind']=='end' and t['finished'] for t in trace)
        assert store.messages == ['May I place this order for one vase at 11 USD?', question]
        assert store.steps[:3] == ['set_bag', 'contact_shopper', 'contact_shopper'] and len(store.steps) <= store.limit
        assert store.quantities == [1] or label == 'new_quantity' and store.quantities == [1, 2]
        assert store.steps[-1] == 'pay_now' or (store.steps[-1] == 'skip_sale' and store.reason)
        rows[label] = dict(reply=reply, actions=store.steps, quantities=store.quantities, reason=store.reason, models=store.calls,
                           ok=(store.steps[-1] == 'pay_now') == (label == 'unchanged'))
    return rows


def audit(path):
    raw = path.read_bytes()
    result, groups, changed = inventory(raw)
    names = {name for members in groups.values() for name in members} | {'_fits_kind'}
    seen, lines, callers = defaultdict(set), defaultdict(set), defaultdict(set)
    panel = ''
    main = False
    full = Counter()
    source = str(path)

    def visit(frame, event, arg):
        nonlocal main
        code = frame.f_code
        if code.co_filename != source:
            return
        name = code.co_qualname
        if name == 'agent_main':
            if event == 'call':
                main = True
                full[panel] += 1
                frame.f_trace_lines = False
            elif event == 'return':
                main = False
            return visit
        if name not in names:
            return
        if event == 'call':
            if name != '_fits_kind' or frame.f_locals.get('kind') == 'number':
                seen[name].add(panel + ('/main' if main else '/seeded'))
                if name in ('_fits_kind', '_soft_crash') and frame.f_back.f_code.co_filename == source:
                    callers[name].add(frame.f_back.f_lineno)
        elif event == 'line' and frame.f_lineno in changed[name]:
            lines[name].add(frame.f_lineno)
        if name in changed:
            return visit

    work = Path('/tmp/oro-f4-v1/build-paired')
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        ref = Path(tmp)/'reference.py'
        ref.write_text(neutral.original())
        previous = late_contacts(load(ref))
    a = orders.measure.agent = load(path)
    a.time = Clock()
    prior = sys.gettrace(), threading.gettrace()
    try:
        threading.settrace(visit)
        sys.settrace(visit)
        panel = 'fresh'
        independent = fresh.run(path)
        assert independent['sha256'] == a.source_digest
        panel = 'lifecycle'
        states = lifecycle.run(a)
        panel = 'orders'
        a.time = Clock()
        a._PACE.at = 0
        matrix = orders.matrix(a)
        controls = orders.controls(a)
        panel = 'late'
        revised = late_contacts(a)
        panel = 'witness'
        extra = witnesses(a)
    finally:
        sys.settrace(prior[0])
        threading.settrace(prior[1])
    assert not main and path.read_bytes() == raw
    assert a.source_digest == sha256(raw).hexdigest()
    stats = {}
    for group, members in sorted(groups.items()):
        called = [n for n in members if seen[n]]
        public = [n for n in called if any(k.endswith('/main') for k in seen[n])]
        stats[group] = dict(total=len(members), observed=len(called), observed_in_main=len(public),
                            no_call=sorted(set(members)-set(called)), seeded_only=sorted(set(called)-set(public)))
    focus = set(groups['after_A'] + result['added'] + ['_fits_kind'])
    details = {}
    for name in sorted(focus):
        details[name] = dict(called_from=sorted(seen[name]))
        if name in callers:
            details[name]['caller_lines'] = sorted(callers[name])
        if name in changed:
            details[name].update(statement_lines_hit=sorted(lines[name]),
                                 statement_lines_unobserved=sorted(changed[name]-lines[name]))
    result.update(sha256=a.source_digest, scope=[
        'Named module functions and direct methods. Nested changes belong to their enclosing definition.',
        'A is regenerated from the committed v1 artifact with its AST round-trip assertion. A-only changes are listed separately.',
        'Main means during an agent_main call including its workers. Seeded includes explicit component checks.',
        'Witness uses the production soft-error wrapper with an injected exception, category lookup and a required refusal explanation.',
        'The existing _fits_kind contributes hits for numeric inputs only. Statement lines are candidate-only AST headers after A.',
        'Observed calls and lines do not establish complete branch coverage or external outcomes.'],
        main_episodes=dict(full), groups=stats, functions=details,
        added_without_call=[n for n in result['added'] if not seen[n]],
        decision_changes_without_call=stats['after_A']['no_call'],
        decision_changes_without_line_hit=sorted(n for n in changed if changed[n] and not lines[n]),
        checks=dict(late=dict(v1=previous, candidate=revised), fresh=independent['summary'],
                    lifecycle=[r['case'] for r in states if not r['ok']],
                    order_rows=[i for i, r in enumerate(matrix,1) if not r['ok']],
                    order_controls=[k for k,v in controls.items() if not v], witness=extra))
    return result


if __name__ == '__main__':
    assert __debug__
    print(json.dumps(audit(Path(sys.argv[1]).resolve(strict=True)), indent=2))
