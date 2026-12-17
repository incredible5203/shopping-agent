"""Consolidate repeated setup and specialize immutable, single-assignment switches."""
import ast
from collections import Counter
import re
from textwrap import dedent, indent


def setup(source):
    blocks = [
        ('_start_visit','environment =', 'self.no_credit ='),
        ('_start_goals','self.brief =', 'self.cart_at ='),
        ('_start_cart','self.cart_seen_at =', 'self.refused_at ='),
        ('_start_review','self.leads =', 'self.trail_room ='),
        ('_start_records','self.id_key =', 'self.pages_read ='),
        ('_start_search','self.shapes =', 'self.cheap_marks ='),
        ('_start_reads','self.env_spent =','self.refuse_trailed ='),
        ('_start_hunt','self.hunt_stem =','self.fit_hunted =')]
    assert '_km_count = _count\n' in source
    before, c = source.split('class Cairn:\n')
    c, k = c.split('class KmAsk:\n')
    for name, first, last in blocks:
        def extract(body):
            start = body.index('        '+first,body.index('    def __init__'))
            end = body.index('\n',body.index('        '+last,start))+1
            assert end <= body.index('\n    def ',body.index('    def __init__')+5)
            return body[start:end]
        a, b = extract(c), extract(k)
        assert a==b.replace('_km_count(', '_count('), (name,a,b)
        assert name not in source
        args = 'self, problem' if name=='_start_visit' else 'self'
        call = '        '+name+'('+args+')\n'
        before += 'def '+name+'('+args+'):\n'+indent(dedent(a),'    ')+'\n'
        c = c.replace(a,call,1)
        k = k.replace(b,call,1)
    return before+'class Cairn:\n'+c+'class KmAsk:\n'+k


def booleans(tree):
    stores = Counter(n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx, (ast.Store,ast.Del)))
    fixed = {n.targets[0].id:n.value.value for n in tree.body if isinstance(n,ast.Assign)
             and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
             and re.match(r'^V[0-9]+_',n.targets[0].id) and isinstance(n.value,ast.Constant)
             and type(n.value.value)==bool and stores[n.targets[0].id]==1}
    assert not any(isinstance(n,ast.arg) and n.arg in fixed for n in ast.walk(tree))
    return fixed


class Specialize(ast.NodeTransformer):
    def __init__(self, flags):
        self.flags = flags

    def visit_Name(self,n):
        if isinstance(n.ctx,ast.Load) and n.id in self.flags:
            return ast.copy_location(ast.Constant(self.flags[n.id]),n)
        return n

    def visit_UnaryOp(self,n):
        self.generic_visit(n)
        if isinstance(n.op,ast.Not) and isinstance(n.operand,ast.Constant) and type(n.operand.value)==bool:
            return ast.copy_location(ast.Constant(not n.operand.value),n)
        return n

    def visit_BoolOp(self,n):
        self.generic_visit(n)
        values = []
        for i,v in enumerate(n.values):
            if isinstance(v,ast.Constant) and type(v.value)==bool:
                if isinstance(n.op,ast.And)==v.value:
                    if i < len(n.values)-1:
                        continue
                else:
                    values.append(v)
                    break
            values.append(v)
        if len(values)==1:
            return values[0]
        n.values = values
        return n

    def visit_IfExp(self,n):
        self.generic_visit(n)
        if isinstance(n.test,ast.Constant) and type(n.test.value)==bool:
            return n.body if n.test.value else n.orelse
        return n


def specialize(src):
    tree = ast.parse(src)
    flags = booleans(tree)
    edits = []
    lines = src.encode().splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1]+len(line))
    def edit(n, replace):
        edits.append((offsets[n.lineno-1]+n.col_offset,offsets[n.end_lineno-1]+n.end_col_offset, replace.encode()))
    def visit(n):
        if isinstance(n,ast.expr) and any(isinstance(v,ast.Name) and v.id in flags and isinstance(v.ctx,ast.Load) for v in ast.walk(n)):
            t = Specialize(flags).visit(n)
            edit(n,ast.unparse(t))
        else:
            for child in ast.iter_child_nodes(n):
                visit(child)
    visit(tree)
    for n in tree.body[:]:
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in flags:
            edits.append((offsets[n.lineno-1],offsets[n.lineno],b''))
            tree.body.remove(n)
    data = src.encode()
    for a,b,value in sorted(edits,reverse=True):
        data = data[:a]+value+data[b:]
    got = ast.parse(data)
    expected = Specialize(flags).visit(ast.parse(src))
    expected.body = [n for n in expected.body if not (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in flags)]
    assert ast.dump(got)==ast.dump(expected)
    return data.decode()


def patch(src):
    return specialize(setup(src))


def prune(source):
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    branches = [n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,ast.Constant)
                and type(n.test.value)==bool]
    for n in sorted(branches,key=lambda n:n.lineno,reverse=True):
        i = n.lineno-1
        assert not n.orelse, (i,lines[i])
        if lines[i].lstrip().startswith('elif '):
            assert n.test.value
            lines[i] = ' '*n.col_offset+'else:\n'
        elif n.test.value:
            lines[i] = ''
            for j in range(n.lineno,n.end_lineno):
                assert not lines[j].strip() or lines[j].startswith('    ')
                lines[j] = lines[j][4:] if lines[j].strip() else lines[j]
        else:
            lines[i:n.end_lineno] = ['']*(n.end_lineno-i)
    class Drop(ast.NodeTransformer):
        def visit_If(self,n):
            self.generic_visit(n)
            if isinstance(n.test,ast.Constant) and type(n.test.value)==bool:
                return n.body if n.test.value else n.orelse
            return n
    reduced = ''.join(lines)
    assert ast.dump(ast.parse(reduced))==ast.dump(Drop().visit(tree))
    return reduced


def inactive(s):
    # The disabled old-price reader returned {} before examining any argument.
    assert "def _v15_raised(agent, lines, dropped, was):\n    try:\n        return {}\n" in s
    def cut(a,b):
        nonlocal s
        assert s.count(a)==1,a
        i = s.index(a)
        s = s[:i]+s[s.index(b,i+len(a)):]
    cut("        if price is not None and False:\n", "        return price\n")
    cut("    if not base and False:\n", "    if not base and obj.left()")
    cut("            cap = None\n            if cap and len(query.split()) > cap:", "            tried.add(query.lower())\n            if _v14_stale")
    cut("        kept = (' A price that rose after the pick", "        if not shown:\n")
    s = s.replace('raised.get(line, price)','price').replace(' + moved + kept + ', ' + moved + ')
    s = s.replace('        raised = {}\n','').replace('            raised = _v15_raised(self, lines, dropped, was)\n','')
    assert 'raised.get(line' not in s
    lines = s.splitlines(keepends=True)
    for n in ast.parse(s).body:
        if isinstance(n,ast.FunctionDef) and n.name in ('_v15_raised','_v14_learn_cap','_v14_query_noun'):
            assert s.count(n.name)==1 and not n.decorator_list
            lines[n.lineno-1:n.end_lineno] = ['']*(n.end_lineno-n.lineno+1)
    s = ''.join(lines)
    for key in ('CHECK_END_V13','CHECK_END_V14','V14_SPARE_MESSAGES','V14_REFUSAL_KEEP','V18_TRAIL_SHARE'):
        assert s.count(key)==1, key
        s,n = re.subn('^'+key+' = .+\n','',s,flags=re.M)
        assert n==1
    return s


def clean(src):
    return inactive(prune(patch(src)))


def final(source):
    s = clean(source)
    def cut(a,b):
        nonlocal s
        assert s.count(a)==1,a
        i = s.index(a)
        s = s[:i]+s[s.index(b,i+len(a)):]
    assert s.count('self.overrides(')==1 and s.count('override_hint')==1
    assert s.count('self.override_held')==3
    cut('    def overrides(self, ident):','    def support(self, ident, need):')
    s = s.replace('    self.override_held = set()\n','')
    cut("                    moved = ''\n                    if moved:","                    self.show_links(lines, self.tail() + 1)")
    assert s.count('v14_unknown_held')==1
    cut('            unknown = []\n            held = self.__dict__.setdefault', "            return ''\n")
    assert s.count('_v18_alone(')==2 and 'def _v18_alone(obj, number, label):\n    try:\n        return False' in s
    cut('def _v18_alone(', 'def _v18_widen_keep(')
    s=s.replace('_v18_alone(self, number, label) or ','')
    s=s.replace("    room = max(1, obj.left())\n    steps = getattr(obj, 'max_steps', 0)\n    return room\n","    return max(1, obj.left())\n")
    for key in ('OVERRIDE_FOR','OVERRIDE_MARK','OVERRIDE_TAKE','OVERRIDE_TAKEN','V14_UNKNOWN_ROOM','KM_NEGATED_BEFORE'):
        assert len(re.findall(r'\b'+key+r'\b',s))==1,key
        s,n = re.subn('^'+key+' = .+\n','',s,flags=re.M)
        assert n==1
    return s


def labels(src):
    """Reuse normalized keys within a call. Keep preferred names and tie order."""
    start = src.index('    def home_label(self, number):')
    end = src.index('    def list_cap(self):',start)
    src = src[:start]+'''    def home_label(self, number):
        key = self.category_key()
        if not key:
            return ''
        item = self.items[number-1]
        preferred = _words(item.shelf),_words(item.name)
        for pool in (self.full,self.rows):
            counts = {}
            for record in pool.values():
                label = str(record.get(key) or '')
                if label and self.owns(item,label):
                    norm = _words(label)
                    counts[norm] = counts.get(norm,0)+1
            if counts:
                for name in preferred:
                    if name in counts:
                        return name
                return max(counts,key=counts.get)
        return ''

'''+src[end:]
    start = src.index('    def answered_label(self, labels, new):')
    end = src.index('    def lane_keys(self, number, table):',start)
    return src[:start]+'''    def answered_label(self, labels, new):
        seen = {}
        for _,key,_,values in self.key_table():
            pool = seen.setdefault(_km_words(key),set())
            for value in values:
                pool.update(_km_roots(value))
        terms = [(_km_spelled(label),seen.get(_km_words(label),set())) for label in labels]
        hits = []
        for need in new:
            prop,_,value = need.partition(':')
            wanted = _km_spelled(prop)
            scores = [len(words & wanted) for words,_ in terms]
            if not any(scores):
                roots = _km_roots(value)
                scores = [len(pool & roots) for _,pool in terms]
            best = max(scores,default=0)
            if best:
                hits.append(scores.index(best))
        return min(hits,default=-1)

'''+src[end:]
