"""Measure independent v23 source reduction trials. Emit optional scratch files only in a new directory."""
import argparse
import ast
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import runpy
from types import CodeType


PIN = '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'


def check_bytes(data):
    assert len(data) < 900000
    return compile(data.decode('utf-8'), 'agent.py', 'exec', dont_inherit=True)


def code_shape(code):
    """Compare every nested code object, excluding source coordinates and CPython caches."""
    constants = tuple(code_shape(v) if isinstance(v, CodeType) else (type(v), v) for v in code.co_consts)
    return (code.co_code, constants, code.co_names, code.co_varnames, code.co_cellvars, code.co_freevars,
            code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount, code.co_flags, code.co_stacksize,
            code.co_exceptiontable, code.co_name, code.co_qualname, code.co_nlocals)


def local_types(data):
    old = check_bytes(data)
    tree = ast.parse(data)
    offsets = list(accumulate([0, *map(len, data.splitlines(keepends=True))]))
    edits = []
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        pending = list(fn.body)
        while pending:
            node = pending.pop()
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                continue
            pending.extend(ast.iter_child_nodes(node))
            if not isinstance(node, ast.AnnAssign) or node.value is None:
                continue
            target, annotation = node.target, node.annotation
            if not isinstance(target, (ast.Attribute, ast.Name)):
                continue
            start = offsets[target.end_lineno - 1] + target.end_col_offset
            stop = offsets[annotation.end_lineno - 1] + annotation.end_col_offset
            assert data[start:stop].startswith(b': ') and b'\n' not in data[start:stop]
            edits.append((start, stop))
    for start, stop in sorted(edits, reverse=True):
        data = data[:start] + data[stop:]
    assert code_shape(check_bytes(data)) == code_shape(old)
    return data, len(edits)


def shared(data):
    """Use only the identical expression forms. Retain every original caller's failure handling."""
    s = data.decode()
    rows = []
    def record(name, before, calls):
        rows.append(dict(group=name, sites=calls, saved=len(before.encode()) - len(s.encode())))

    def lift(owner, name, expr, inputs='', aliases=()):
        nonlocal s
        before = s
        assert 'self.' + name not in s and 'def ' + name + '(' not in s
        args = (', ' + inputs) if inputs else ''
        helper = f'    def {name}(self{args}):\n        return {expr}\n\n'
        tree = ast.parse(s)
        lines = s.encode().splitlines(keepends=True)
        offsets = list(accumulate([0, *map(len, lines)]))
        places = {(expr, inputs), *aliases}
        parsed = {old.encode(): (ast.dump(ast.parse(old, mode='eval').body), params) for old, params in places}
        isolated, = [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == 'proven_basket']
        cuts = []
        raw = s.encode()
        for node in ast.walk(tree):
            if not isinstance(node, ast.expr):
                continue
            # This function is also used unbound with an independent basket adapter.
            if isolated.lineno <= node.lineno <= isolated.end_lineno:
                continue
            a = offsets[node.lineno-1]+node.col_offset
            b = offsets[node.end_lineno-1]+node.end_col_offset
            chunk = raw[a:b]
            if chunk in parsed and ast.dump(node) == parsed[chunk][0]:
                cuts.append((a, b, ('self.'+name+'('+parsed[chunk][1]+')').encode()))
        assert len(cuts) > 1, (name, len(cuts))
        for a,b,body in sorted(cuts, reverse=True):
            raw = raw[:a]+body+raw[b:]
        anchor = 'class ' + owner + ':\n\n'
        assert raw.count(anchor.encode()) == 1
        s = raw.decode().replace(anchor, anchor+helper)
        record(name, before, len(cuts))

    lift('Request', 'per_item_budget', "self.brief.get('budget_scope') == 'each'")
    lift('Request', 'has_budget', 'isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool))')
    lift('CartLines', 'positive_lines', '[i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]')
    lift('CartLines', 'current_view', 'self.cart_view is not None and self.cart_seen_at >= self.cart_at')
    lift('CartLines', 'positive_cart', '{i: self.held_units(i) or 0 for i in self.cart_ids() if (self.held_units(i) or 0) > 0}')
    lift('CartGate', 'cart_revision', "self.cart_mark() + f'#{self.version}'")
    lift('CartGate', 'order_args', "_shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)", 'buy, faults')
    lift('Runtime', 'tool_fields', "(self.schemas.get(name) or {}).get('properties') or {}", 'name',
         [("(self.schemas.get(tool) or {}).get('properties') or {}", 'tool')])

    before = s
    gate = r"'Before going on, Aura did the steps the request asks for:\n'"
    assert s.count(gate)==6
    s = s.replace(gate, 'PROCESS_REPORT').replace('SHOW_CHARS = ', f'PROCESS_REPORT = {gate}\nSHOW_CHARS = ')
    record('process report prefix', before, 6)

    before = s
    body = """            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
"""
    assert s.count(body)==6
    s = s.replace(body, '            args, faults = self.cart_args(cart, args)\n')
    helper = """    def cart_args(self, cart, args):
        faults = []
        args = _shape(args, self.schemas.get(cart), 'args', faults)
        return args, faults

"""
    s = s.replace('class CartLines:\n\n','class CartLines:\n\n'+helper)
    record('cart_args', before, 6)

    before = s
    page = """self.paged_obs.append(seen)
            shown_text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)"""
    deeper = page.replace('\n','\n    ')
    assert s.count(page)==4 and s.count(deeper)==1
    for target in (page, deeper):
        s = s.replace(target, 'shown_text = self.remember_page(name, call, seen)')
    entry = '    def read_next_pages('
    pos = s.index(entry)
    helper = '    def remember_page(self, name, call, seen):\n        '+page.replace('\n            ','\n        ')+'\n        return shown_text\n\n'
    s = s[:pos]+helper+s[pos:]
    record('remember_page', before, 5)

    before = s
    functions = {}
    lines = s.splitlines(keepends=True)
    for n in ast.walk(ast.parse(s)):
        if isinstance(n, ast.FunctionDef) and n.name in ('tell_deep_pages', 'tell_narrow_pages', 'tell_changed_pages'):
            functions[n.name]=''.join(lines[n.lineno:n.end_lineno-1])
    block = functions['tell_deep_pages']
    assert len(functions)==3 and all(c.replace('turn','page')==block for c in functions.values())
    for name in functions:
        old = '    def '+name+'(self, got, name, wanting):\n'
        assert old+functions[name] in s
        s = s.replace(old+functions[name], old+'        texts, which = self.page_summary(got, name, wanting)\n')
    pos = s.index('    def tell_deep_pages(')
    s = s[:pos]+'    def page_summary(self, got, name, wanting):\n'+block+'        return texts, which\n\n'+s[pos:]
    record('page_summary', before, 3)
    check_bytes(s.encode())
    def search(raw):
        return ast.dump(next(n for n in ast.walk(ast.parse(raw))
                             if isinstance(n, ast.FunctionDef) and n.name == 'proven_basket'))
    assert search(data) == search(s)
    return s.encode(), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    base = args.source.read_bytes()
    assert sha256(base).hexdigest() == PIN
    check_bytes(base)
    if args.out:
        args.out.mkdir()
    deletion = runpy.run_path(str(Path(__file__).with_name('deletion_trial.py')))['arm']
    deleted, cuts = deletion(base)
    combined, edits = shared(deleted)
    reused, standalone = shared(base)
    report = dict(source=PIN, baseline=len(base), removed=cuts, shared_on_base=standalone, shared_after_deletion=edits, arms={})
    for key, data in [('D',deleted), ('R',reused), ('DR',combined), ('L',base), ('DRL',combined)]:
        count = 0
        if key.endswith('L'):
            data, count = local_types(data)
        check_bytes(data)
        report['arms'][key] = dict(bytes=len(data), saved=len(base)-len(data), room=899999-len(data),
                                   local_annotations=count, sha256=sha256(data).hexdigest())
        if args.out:
            (args.out/(key+'.py')).write_bytes(data)
    assert args.source.read_bytes() == base
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
