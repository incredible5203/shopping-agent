"""Consolidate equal routines, while retaining per-controller state and public methods."""
import ast
from collections import Counter
import textwrap


def patch(src):
    tree = ast.parse(src)
    functions = {n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    methods = {c.name:{n.name:n for n in c.body if isinstance(n,ast.FunctionDef)}
               for c in tree.body if isinstance(c,ast.ClassDef)}
    lines = src.splitlines(keepends=True)
    def body(node):
        return ''.join(lines[node.lineno-1:node.end_lineno])
    def put(node, code):
        lines[node.lineno-1:node.end_lineno] = [code]+['']*(node.end_lineno-node.lineno)
    def common(a, b):
        assert ast.dump(ast.parse(textwrap.dedent(a))) == ast.dump(ast.parse(textwrap.dedent(b)))

    # Verify the equal dependencies, isolate the spelling maps, limits and diagnostics.
    for alias in ('_km_fact_block = _fact_block','_km_words = _words','_km_stem = _stem','KM_ID_FIELD = ID_FIELD'):
        assert src.count(alias+'\n') == 1
    a, b = [methods[c]['key_table'] for c in ('Cairn','KmAsk')]
    first, second = body(a), body(b)
    spread = "                self.key_spread[(label, name)] = (group['n'], len(set(slot['plain'].values())))\n"
    init = '        self.key_spread = {}\n'
    assert second.count(spread) == second.count(init) == 1
    common(first,second.replace(spread,'').replace(init,'').replace('_km_','_').replace('KM_TABLE_KEYS','TABLE_KEYS'))
    core = second.replace('def key_table(self)', 'def _key_table(self, spelling, limit, measure)').replace('_km_FIRST_SPELLING','spelling').replace('KM_TABLE_KEYS','limit').replace('_km_','_')
    core = core.replace(init, '        if measure:\n    '+init).replace(spread, '                if measure:\n    '+spread)
    put(a,core+'\n'+first.splitlines()[0]+'\n        return self._key_table(_FIRST_SPELLING, TABLE_KEYS, False)\n')
    put(b,second.splitlines()[0]+'\n        return Cairn._key_table(self, _km_FIRST_SPELLING, KM_TABLE_KEYS, True)\n')

    # Share the row reader only. The buyer keeps its current-invoice override.
    initial = '        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None\n'
    old = body(methods['KmAsk']['price_of'])
    raw = old[old.index(initial):]
    helper = body(functions['_v22_row_price']).split('\n',1)[1]
    common(raw.replace('(self.rows.get(ident) or {})','row').replace('self.price_key','obj.price_key'),helper)
    use = '        return _v22_row_price(self, self.rows.get(ident) or {}) if self.price_key else None\n'
    put(methods['KmAsk']['price_of'],old.replace(raw,use))
    buyer = methods['Cairn']['price_of']
    old = raw.replace('        return float(value)','        price = float(value)')
    assert body(buyer).count(old)==1
    put(buyer,body(buyer).replace(old,use.replace('return ','price = ')))

    # Keep the independent maps through the whole recursive traversal.
    join, fold = functions['_join_twins'], functions['_fold_twins']
    for node in (join,fold):
        other = functions['_km_'+node.name[1:]]
        common(body(node),body(other).replace('_km_','_').replace('KM_ID_FIELD','ID_FIELD'))
    put(join,body(join).replace('value: str)', 'value: str, spelling=None)').replace(
        '    _FIRST_SPELLING[joined] = _FIRST_SPELLING.get(held, held)',
        '    if spelling is None:\n        spelling = _FIRST_SPELLING\n    spelling[joined] = spelling.get(held, held)'))
    put(fold,body(fold).replace('depth: int=0)', 'depth: int=0, spelling=None)').replace(
        'depth + 1)', 'depth + 1, spelling)').replace('_join_twins(out[first], value)', '_join_twins(out[first], value, spelling)'))
    put(functions['_km_join_twins'],'')
    put(functions['_km_fold_twins'], 'def _km_fold_twins(node, depth=0):\n    return _fold_twins(node, depth, _km_FIRST_SPELLING)\n')
    assert ast.dump(methods['Item']['__init__']) == ast.dump(methods['KM_Item']['__init__'])
    put(methods['KM_Item']['__init__'],'    __init__ = Item.__init__\n')
    # Paging, free-text extraction and search defaults share most of their code.
    # Preserve the interview-only fallback and the buyer-only envelope decoding.
    def pair(method):
        return methods['Cairn'][method], methods['KmAsk'][method]
    ca, km = pair('paging')
    common(body(ca).replace('        observation = _unwrapped(observation)\n',''), body(km))
    put(ca,body(km).replace('def paging(', 'def _page_result(')+'\n'+body(ca).splitlines()[0]+'\n        return self._page_result(name, _unwrapped(observation))\n')
    put(km, '    paging = Cairn._page_result\n')
    ca, km = pair('loose_lines')
    common(body(ca).replace('key, value in observation.items()', 'value in observation.values()'),body(km))
    put(km,'    loose_lines = Cairn.loose_lines\n')
    ca, km = pair('cap_template')
    assert '_km_snake = _snake\n' in src and 'KM_QUERY_WORDS = QUERY_WORDS\n' in src
    assert src.count("LIST_MODE = 'field|filter|facet|brows|categor|list|structured'\n")==2
    common(body(ca),body(km).replace(' or self.unnamed_cap(tool)','').replace('KM_','').replace('_km_snake','_snake'))
    put(ca,body(ca).replace('def cap_template(self)', 'def cap_template(self, infer=False)').replace(
        '            caps = self.cap_keys(tool)\n','            caps = self.cap_keys(tool)\n            if infer and not caps:\n                caps = self.unnamed_cap(tool)\n'))
    put(km,body(km).splitlines()[0]+'\n        return Cairn.cap_template(self, True)\n')

    # The former price collector has no caller after billing gained its own reader.
    calls = [n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
             and n.func.id == '_receipt_read']
    assert len(calls)==5 and all(len(n.args)<=4 and not n.keywords for n in calls)
    reader = functions['_receipt_read']
    code = body(reader).replace(', quotes=None, price_key=None','')
    code = code.replace("                if quotes is not None and price_key and price_key in node:\n                    quotes.setdefault(ident, []).append(node[price_key])\n",'')
    assert 'quotes' not in code
    put(reader,code)
    return prune(''.join(lines))


def prune(src):
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    reads = Counter(n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load))
    assert not set(reads) & {'globals','locals','inspect','vars'}
    strings = {n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)}
    for stmt in tree.body:
        if not isinstance(stmt,ast.Assign) or len(stmt.targets)!=1 or stmt.lineno!=stmt.end_lineno:
            continue
        lhs,rhs = stmt.targets[0],stmt.value
        if isinstance(lhs,ast.Tuple) and isinstance(rhs,ast.Tuple) and all(isinstance(n,ast.Name) and n.id.startswith('KM_') for n in lhs.elts):
            pairs = [(n.id,v) for n,v in zip(lhs.elts,rhs.elts,strict=True)]
            if not all(isinstance(v,ast.Constant) for _,v in pairs):
                continue
            live = [(k,v) for k,v in pairs if reads[k] or k in strings]
            if len(live)<len(pairs):
                lines[stmt.lineno-1] = ', '.join(k for k,_ in live)+' = '+', '.join(ast.unparse(v) for _,v in live)+'\n' if live else ''
        elif isinstance(lhs,ast.Name) and lhs.id in ('_km_filler','KM_MESSAGE_FIELD','KM_NOT_MESSAGE','TOTAL_KEY','KM_ID_FIELD','KM_LIST_MODE'):
            assert isinstance(rhs,(ast.Name,ast.Constant))
            if not reads[lhs.id] and lhs.id not in strings:
                lines[stmt.lineno-1] = ''
    return ''.join(lines)
