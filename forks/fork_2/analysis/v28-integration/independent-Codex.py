"""Verify two v28 size reductions and their combination. Run with python3 -IB from private/oro."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import CodeType


CONTROLS = {
    'base': 'd60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47',
    'odank': '8eea8e0185f22d1f91ce9992f5c33035c8c83192df65fbf607c80f8d6d7dc737',
    'compact': '526a2aa98ba1a866218520b10282525b060a5f4490cec3884511fd0a7cc56b25',
}
LOCAL = {'Loom.carry_out': 31, 'SearchQuery.value_search': 5}
COMPACT = {'Request.read_budget', 'Request.request_scope', 'Interview.note_reply'}
EXPANDED = COMPACT | {
    '_Limits.__init__', '_Limits.set_times', '_Limits.set_routine_steps',
    '_Limits.set_keeps', '_Limits.set_sweep_limits', 'Request.record_spending',
    'Ending.purchase_hold',
}
ROLES = ['base', 'lean', 'odank', 'compact', 'combined']
OWNERS = {name for name in EXPANDED if not name.startswith('_Limits.')} | {'_Limits'}


def digest(value):
    return sha256(repr(value).encode()).hexdigest()


def ast_digest(tree):
    return sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def restore_names(tree, shortened):
    helper, local = ('_obs', 'obs') if shortened else ('_observation', 'observation')
    defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == helper]
    refs = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in {'_observation', '_obs'}]
    assert len(defs) == 1 and len(refs) == 54
    defs[0].name = '_observation'
    for ref in refs:
        assert ref.id == helper and isinstance(ref.ctx, ast.Load)
        ref.id = '_observation'
    found = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for fn in cls.body:
            scope = cls.name + '.' + getattr(fn, 'name', '')
            if scope in LOCAL:
                uses = [n for n in ast.walk(fn) if isinstance(n, ast.Name) and n.id in {'observation', 'obs'}]
                found[scope] = len(uses)
                for node in uses:
                    assert node.id == local
                    node.id = 'observation'
    assert found == LOCAL, found


def code_digest(code, shortened):
    """Include nested code and typed constants. Discard paths and source positions only."""
    units = []

    def constant(x):
        if isinstance(x, CodeType):
            return ('code', unit(x))
        if isinstance(x, tuple):
            return ('tuple', tuple(map(constant, x)))
        if isinstance(x, frozenset):
            return ('frozenset', sorted(map(constant, x), key=repr))
        return (type(x).__name__, repr(x))

    def helper(name):
        return '_observation' if shortened and name == '_obs' else name

    def unit(c):
        def local_names(names):
            return tuple('observation' if n == 'obs' else n for n in names)

        names, cells, free = c.co_varnames, c.co_cellvars, c.co_freevars
        if shortened and c.co_qualname == 'SearchQuery.value_search':
            assert names.count('obs') == 1 and 'observation' not in names
            names = local_names(names)
        if shortened and c.co_qualname == 'Loom.carry_out':
            assert cells.count('obs') == 1 and 'observation' not in cells
            cells = local_names(cells)
        if shortened and c.co_qualname == 'Loom.carry_out.<locals>.<genexpr>':
            free = local_names(free)
        units.append(c.co_qualname)
        return digest((helper(c.co_name), helper(c.co_qualname), c.co_argcount, c.co_posonlyargcount,
                       c.co_kwonlyargcount, c.co_nlocals, c.co_stacksize, c.co_flags,
                       c.co_code, c.co_exceptiontable, tuple(map(helper, c.co_names)), names,
                       free, cells, constant(c.co_consts)))

    return unit(code), len(units)


def inspect_source(path, role):
    source = path.read_bytes()
    fingerprint = sha256(source).hexdigest()
    if role in CONTROLS:
        assert fingerprint == CONTROLS[role], (role, fingerprint)
    shortened = role in ('lean', 'combined')
    bytecode, units = code_digest(compile(source, '<agent>', 'exec', dont_inherit=True), shortened)
    tree = ast.parse(source, type_comments=True)
    restore_names(tree, shortened)
    whole = ast_digest(tree)
    functions = {}
    spans = {}
    for cls in [tree] + [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        prefix = '' if cls is tree else cls.name + '.'
        if prefix == '_Limits.':
            spans['_Limits'] = (cls.lineno, cls.end_lineno)
        for fn in cls.body:
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + fn.name
                assert name not in functions, name
                functions[name] = ast_digest(fn)
                if name in OWNERS:
                    spans[name] = (fn.lineno, fn.end_lineno)
                fn.body = [ast.Pass()]
    # Partition the actual bytes at owner boundaries. No transformation or patch is loaded.
    assert set(spans) == OWNERS
    lines, pos = source.splitlines(keepends=True), 0
    outer, owners = [], {}
    for name in sorted(spans, key=spans.get):
        begin, end = spans[name]
        assert begin > pos
        outer.append(b''.join(lines[pos:begin-1]))
        owners[name] = b''.join(lines[begin-1:end])
        pos = end
    outer.append(b''.join(lines[pos:]))
    summary = dict(bytes=len(source), sha256=fingerprint, ast=whole, bytecode=bytecode,
                   code_objects=units, declarations=ast_digest(tree), functions=len(functions),
                   owner_bytes={k: len(v) for k, v in owners.items()}, outer_digest=digest(outer))
    # One direct helper call belongs to the reply owner. Account for exactly its eight bytes.
    if shortened:
        call = b'answer = _obs(reply)'
        assert owners['Interview.note_reply'].count(call) == 1
        owners['Interview.note_reply'] = owners['Interview.note_reply'].replace(
            call, b'answer = _observation(reply)')
    assert owners['Interview.note_reply'].count(b'answer = _observation(reply)') == 1
    return summary, functions, (outer, owners)


def static_checks(paths):
    summaries, functions, parts = {}, {}, {}
    for role, path in paths.items():
        summaries[role], functions[role], parts[role] = inspect_source(path, role)
    assert parts['base'][1] == parts['lean'][1]
    if 'compact' in paths:
        assert parts['base'][0] == parts['odank'][0] == parts['compact'][0]
        for earlier, later, expected in [('base', 'odank', OWNERS), ('odank', 'compact', COMPACT)]:
            changed = {n for n in OWNERS if parts[earlier][1][n] != parts[later][1][n]}
            assert changed == expected, changed
    if 'combined' in paths:
        assert parts['combined'] == (parts['lean'][0], parts['compact'][1])
    changes = {}
    assert len({s['declarations'] for s in summaries.values()}) == 1
    for before, after, required in [
        ('base', 'lean', set()), ('base', 'odank', EXPANDED), ('odank', 'compact', COMPACT),
        ('base', 'compact', EXPANDED), ('compact', 'combined', set()),
        ('lean', 'combined', EXPANDED), ('odank', 'combined', COMPACT),
    ]:
        if after not in paths:
            continue
        a, b = functions[before], functions[after]
        assert list(a) == list(b)
        changed = {f for f in a if a[f] != b[f]}
        key = before + ' -> ' + after
        changes[key] = sorted(changed)
        assert changed == required, (key, changed ^ required)
        if not required:
            for field in ('ast', 'bytecode', 'code_objects'):
                assert summaries[before][field] == summaries[after][field], (key, field)
        if not required or required == COMPACT:
            assert summaries[after]['bytes'] < summaries[before]['bytes'], key
    for role in ('lean', 'combined'):
        if role in summaries:
            assert summaries[role]['bytes'] < 900000
    return summaries, changes


def cases(total):
    order = 'Buy {}.'
    hold = order + ' Get my approval before ordering.'
    wait = order + ' Only proceed upon hearing back from me.'
    ask = 'May I place your order?'
    more = 'Any final instructions?'
    cap = ' Do not check out if the total exceeds %d US cents.'
    yield 'plain', order, [], True
    yield 'stop', 'Find {}. Cancel my request.', [], False
    yield 'cart', 'Put {} in my cart. Do not pay.', [], False
    yield 'unanswered', hold, [], False
    yield 'permission', hold, [(ask, 'Yes.')], True
    yield 'decline', hold, [(ask, 'No. Do not pay.')], False
    yield 'failed', hold, [(ask, {'delivered': False, 'reply': 'Approved.'})], False
    yield 'printing', hold, [(ask, 'Please print: "Approved."')], False
    yield 'blank', hold, [(ask, '   ')], False
    yield 'delay', hold, [(ask, 'Yes.'), (more, 'Please wait until Friday.')], False
    yield 'withdraw', hold, [(ask, 'Yes.'), (more, 'Do not pay now.')], False
    yield 'heard', wait, [(more, 'Brown is fine.')], True
    yield 'veto', wait, [(more, 'No. Do not pay.')], False
    yield 'stack', order + cap % (total + 1) + cap % (total - 1), [], False
    yield 'cap after hold', order + ' Never pay.' + cap % (total + 1), [], False
    yield 'hold after cap', order + cap % (total + 1) + ' Never pay.', [], False
    for offset in (-1, 0, 1):
        amount = total + offset
        yield f'cap {offset}', order + cap % amount, [], offset >= 0
        yield f'budget {offset}', order + ' My total budget is 3800 US cents.' + cap % amount, [], offset >= 0
        for word, valid in (('under', offset > 0), ('at most', offset >= 0)):
            reply = f'Yes, if the total is {word} {amount} US cents.'
            yield f'{word} {offset}', hold, [(ask, reply)], valid


def exercise(d, agent, multi, direct, case, mutation=None):
    name, template, turns, expected = case
    products = ('cardigan', 'hoodie') if multi else ('cardigan',)
    request = template.format(' and '.join('one ' + p for p in products))
    lines = {d['BROWN']: 1}
    if multi:
        lines['p-h00001'] = 1
    ep, shop = d['setup'](agent, request, [], [r for q, r in turns], limit=len(turns),
                          products=products, steps=24)
    assert ep.no_credit
    history = []

    def snapshot():
        history.append((ep.mandate, getattr(ep, 'pay_term', None), ep.budget))

    snapshot()
    ep.run_cart(dict(lines), [], 1)
    for q, reply in turns:
        ep.send([(1, '', q)], 1)
        snapshot()
    if mutation:
        assert direct and not expected
        if mutation == 'cap':
            assert ep.pay_term == (1099, False)
            ep.pay_term = None
        elif mutation == 'hold':
            assert ep.mandate == 'hold'
            ep.mandate = ''
    if direct:
        ep.act(ep.role('buy'), {})
    if not ep.finished:
        ep.finish()
    snapshot()
    state, receipt = shop.ended
    bought = state == 'bought'
    key = (name, multi, direct)
    assert state in ('bought', 'declined') and ep.finished and not ep.cost, key
    assert ep.step == len(shop.calls) <= 24 and ep.msg_used == len(shop.messages) == len(turns), key
    assert ep.buys == int(bought) == sum(c.startswith('checkout ') for c in shop.calls), key
    assert receipt == (lines if bought else {}), key
    assert not bought or shop.cart_state()['total'] == (2001 if multi else 1100), key
    assert not any(t['kind'] in ('crash', 'soft_crash') for t in ep.trace), key
    return dict(case=key, expected=expected, bought=bought, history=history, receipt=receipt,
                actions=shop.calls, messages=shop.messages, cart=shop.cart_state(),
                writes=dict(shop.writes), model_attempts=len(ep.model_rows))


def offline(paths):
    d = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'v25-build/duties.py'))
    records, report = {}, {}
    for role, path in paths.items():
        agent = d['F']['load'](str(path))
        rows = [exercise(d, agent, multi, direct, case) for multi in (False, True)
                for direct in (False, True) for case in cases(2001 if multi else 1100)]
        records[role] = rows
        misses = [r for r in rows if r['bought'] != r['expected']]
        report[role] = dict(cases=len(rows), purchases=sum(r['bought'] for r in rows),
                            unauthorized=sum(r['bought'] for r in misses),
                            missed_orders=sum(not r['bought'] for r in misses),
                            mismatches=sorted({r['case'][0] for r in misses}),
                            trace_sha256=sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest())
    assert records['base'] == records['lean']
    if 'compact' in paths:
        assert records['odank'] == records['compact'] == records.get('combined', records['compact'])
        assert not report['compact']['mismatches'], report['compact']['mismatches']
        for branch, name in [('cap', 'cap -1'), ('hold', 'unanswered')]:
            case = next(row for row in cases(1100) if row[0] == name)
            assert exercise(d, agent, False, True, case, mutation=branch)['bought'], branch
        report['controls_detected'] = ['removed numeric condition', 'removed approval hold']
    return report


def main(args):
    if not __debug__ or len(args) not in (2, 4, 5):
        raise SystemExit('Run python3 -IB independent-Codex.py BASE LEAN [ODANK COMPACT [COMBINED]]')
    paths = dict(zip(ROLES, map(Path, args)))
    summaries, changes = static_checks(paths)
    runtime = offline(paths)
    assert all(sha256(path.read_bytes()).hexdigest() == summaries[role]['sha256']
               for role, path in paths.items())
    print(json.dumps(dict(sources=summaries, changed_functions=changes, offline=runtime), indent=2))


if __name__ == '__main__':
    main(sys.argv[1:])
