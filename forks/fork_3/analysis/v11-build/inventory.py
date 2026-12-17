"""Read-only, source-level inventory. Run inventory.py PARENT CLEAN FINAL."""
import argparse
import ast
from collections import Counter, defaultdict
from copy import copy
from hashlib import sha256
import json
from pathlib import Path
import symtable
import sys

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DEFINITIONS = FUNCTIONS + (ast.ClassDef,)
BUYER, INTERVIEW = 'Cairn', 'KmAsk'


def definitions(tree):
    """Include definitions nested in compound blocks, with their lexical owner."""
    def walk(node, scope, owner):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, DEFINITIONS):
                name = scope + child.name
                yield name, owner, child
                yield from walk(child, name + '.', child)
            else:
                yield from walk(child, scope, owner)
    yield from walk(tree, '', tree)


def module_bindings(tree):
    """Only assignment targets. Never include a comprehension's local bindings."""
    def names(target, unpacked=False):
        if isinstance(target, ast.Name):
            if target.id != '__all__':
                yield target.id, target.lineno, unpacked
        elif isinstance(target, (ast.List, ast.Tuple)):
            for sub in target.elts:
                yield from names(sub, True)
        elif isinstance(target, ast.Starred):
            yield from names(target.value, True)

    def visit(node):
        if isinstance(node, DEFINITIONS):
            return
        if isinstance(node, ast.Assign):
            for target in node.targets:
                yield from names(target)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            yield from names(node.target)
        else:
            for child in ast.iter_child_nodes(node):
                yield from visit(child)
    return list(visit(tree))


def global_references(table):
    # A same-named local in an unrelated function is not a module read.
    result = {sym.get_name() for sym in table.get_symbols()
              if sym.is_referenced() and sym.is_global()}
    for child in table.get_children():
        result.update(global_references(child))
    return result


def literal(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def state_writes(nodes, parents):
    """Flag direct fields and literal __dict__ keys that have no observed reader."""
    stores, reads = defaultdict(list), set()
    for node in nodes:
        if isinstance(node, ast.Attribute):
            if isinstance(node.ctx, ast.Store):
                stores[node.attr].append((node.lineno, ast.unparse(node.value)))
            elif isinstance(node.ctx, ast.Load):
                reads.add(node.attr)
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == '__dict__':
            key = literal(node.slice)
            if key and isinstance(node.ctx, ast.Store):
                stores[key].append((node.lineno, ast.unparse(node.value)))
            elif key:
                reads.add(key)
        elif isinstance(node, ast.Call) and node.args:
            fn = node.func
            if (isinstance(fn, ast.Name) and fn.id in ('getattr', 'hasattr')
                    and len(node.args) > 1):
                reads.add(literal(node.args[1]))
            if not (isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Attribute)
                    and fn.value.attr == '__dict__' and literal(node.args[0])):
                continue
            key, use = literal(node.args[0]), parents[node]
            if (fn.attr == 'setdefault' and isinstance(use, ast.Attribute)
                    and use.attr in ('append', 'update', 'add', 'extend')):
                stores[key].append((node.lineno, ast.unparse(fn.value)))
            else:
                reads.add(key)
    return [dict(name=k, writes=[dict(line=line, receiver=receiver) for line,receiver in sorted(stores[k])])
            for k in sorted(stores.keys()-reads)]


def fingerprint(node):
    return sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def exact_groups(defs):
    groups = defaultdict(list)
    for name, _, node in defs:
        if isinstance(node, FUNCTIONS):
            other = copy(node)
            other.name = '_'
            groups[fingerprint(other)].append(dict(name=name, first=node.lineno, last=node.end_lineno))
    return [dict(ast_sha256=digest, definitions=items)
            for digest, items in groups.items() if len(items) > 1]


def statement_suites(controllers):
    """Each suite stays within one method and one lexical statement list."""
    for controller in controllers:
        for method in controller.body:
            if not isinstance(method, FUNCTIONS):
                continue
            for node in ast.walk(method):
                for _, suite in ast.iter_fields(node):
                    if isinstance(suite, list) and suite and all(isinstance(s, ast.stmt) for s in suite):
                        yield controller.name, method.name, suite


def runs(suites, signatures):
    index = defaultdict(list)
    for cls, method, stmts in suites:
        if cls == INTERVIEW:
            for j, stmt in enumerate(stmts):
                index[signatures[stmt]].append((method,stmts,j))
    pairs = []
    for cls, method, left in suites:
        if cls != BUYER:
            continue
        for i, stmt in enumerate(left):
            for other, right, j in index.get(signatures[stmt],()):
                if i and j and signatures[left[i-1]] == signatures[right[j-1]]:
                    continue
                count = 1
                while (i+count<len(left) and j+count<len(right)
                       and signatures[left[i+count]] == signatures[right[j+count]]):
                    count += 1
                a,b = left[i].lineno,left[i+count-1].end_lineno
                c,d = right[j].lineno,right[j+count-1].end_lineno
                length = min(b-a+1,d-c+1)
                if length >= 12 or (count >= 3 and length >= 6):
                    pairs.append((a,b,c,d,method,other,count))
    # Nested suites often lie wholly inside the same matching outer statement.
    kept = []
    for pair in sorted(pairs,key=lambda p: (p[0]-p[1]+p[2]-p[3], p)):
        a,b,c,d = pair[:4]
        if not any(x<=a and y>=b and z<=c and w>=d for x,y,z,w,*_ in kept):
            kept.append(pair)
    return kept


def compare_controllers(tree, names):
    controllers = [c for c in tree.body if isinstance(c,ast.ClassDef) and c.name in (BUYER,INTERVIEW)]
    suites = list(statement_suites(controllers))
    statements = {s for _,_,suite in suites for s in suite}
    original = {s:fingerprint(s) for s in statements}
    exact = runs(suites,original)
    # Only the AST for this report is modified, after all exact analysis is done.
    # This second pass is a similarity heuristic, never evidence of equivalence.
    changed = {}
    for c in controllers:
        for n in ast.walk(c):
            if not isinstance(n,ast.Name) or not isinstance(n.ctx,ast.Load):
                continue
            target = n.id[3:] if n.id.startswith('KM_') else '_'+n.id[4:] if n.id.startswith('_km_') else None
            if target and target in names and n.id in names:
                changed[n.id] = target
                n.id = target
    similar = runs(suites,{s:fingerprint(s) for s in statements})
    additional = [r for r in similar if r not in exact]

    def rows(matches):
        return [dict(Cairn=dict(method=m, first=a, last=b),KmAsk=dict(method=n, first=c, last=d),
                     statements=count) for a,b,c,d,m,n,count in matches]
    return dict(exact_count=len(exact), exact=rows(exact), normalized_additional_count=len(additional),
                normalized_additional=rows(additional), naming_pairs_checked=len(changed))


def inventory(path):
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    tree = ast.parse(text, type_comments=True)
    table = symtable.symtable(text, 'input.py', 'exec')
    refs = global_references(table)
    nodes = list(ast.walk(tree))
    parents = {child:n for n in nodes for child in ast.iter_child_nodes(n)}
    literal_strings = {n.value for n in nodes if isinstance(n,ast.Constant) and isinstance(n.value,str)}
    exports = {literal(x) for n in tree.body if isinstance(n,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='__all__' for t in n.targets)
               and isinstance(n.value,(ast.Tuple,ast.List,ast.Set)) for x in n.value.elts}
    attr_reads = Counter(n.attr for n in nodes if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Load))
    name_reads = Counter(n.id for n in nodes if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load))
    # With deferred annotations these are visible API names but not runtime loads.
    annotations = defaultdict(list)
    for node in nodes:
        hint = node.returns if isinstance(node,FUNCTIONS) else getattr(node,'annotation',None)
        if hint:
            for part in ast.walk(hint):
                if isinstance(part,ast.Name):
                    annotations[part.id].append(part.lineno)
    bindings = module_bindings(tree)
    missing = [dict(name=k,line=line,unpacked=unpacked,possible_string_use=k in literal_strings,
                    exported=k in exports,attribute_reads=attr_reads[k])
               for k,line,unpacked in bindings if k not in refs]
    unread = sorted({row['name'] for row in missing})
    defs = list(definitions(tree))
    groups = exact_groups(defs)
    unreferenced = []
    for name, owner, fn in defs:
        key = fn.name
        if isinstance(owner,ast.Module):
            read = key in refs
        elif isinstance(owner,ast.ClassDef):
            read = attr_reads[key] or name_reads[key]
        else:
            read = name_reads[key]
        if read:
            continue
        if key in exports or name=='agent_main':
            kind = 'external entry or export'
        elif key.startswith('__') and key.endswith('__'):
            kind = 'implicit protocol'
        elif key in annotations:
            kind = 'annotation reference'
        elif key in literal_strings or attr_reads[key]:
            kind = 'possible dynamic or attribute use'
        else:
            kind = 'no observed static use'
        unreferenced.append(dict(name=name, line=fn.lineno, classification=kind, annotation_lines=sorted(annotations[key])))
    counts = Counter('module' if isinstance(o,ast.Module) else 'method' if isinstance(o,ast.ClassDef)
                     else 'nested' for _,o,f in defs if isinstance(f,FUNCTIONS))
    fields = state_writes(nodes,parents)
    sequences = compare_controllers(tree, set(table.get_identifiers()))
    return dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), lines=len(text.splitlines()),
                functions=dict(counts), duplicate_function_group_count=len(groups), duplicate_function_groups=groups,
                module_assignments=dict(binding_sites=len(bindings), distinct_names=len({r[0] for r in bindings}),
                                        unread_sites=len(missing), unread_names=len(unread),
                                        unread_unpacking_sites=sum(r['unpacked'] for r in missing), unread=missing),
                definitions_without_direct_reads=unreferenced,
                field_writes_without_observed_reads=fields,
                controller_sequences=sequences)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ('parent','clean','final'):
        parser.add_argument(role,type=Path)
    args = parser.parse_args()
    reports = {role:inventory(path) for role,path in vars(args).items()}
    meta = dict(
        exact_functions='Same AST except the outer function name and source locations. Signatures, defaults, decorators, literals, nested names and referenced identifiers stay significant.',
        sequences='Maximal contiguous runs within a suite of a method on each controller. At least 3 statements spanning 6 lines, or a run of 12 lines. Contained pairs suppressed. A normalized run can contain an exact subrun.',
        normalization='Only the second pass folds KM_ and _km_ name loads to an existing module counterpart. Different values, object state, imports and side effects can make similar runs inequivalent.',
        assignments='Assignment and annotated assignment targets at module scope, including unpacking and conditional blocks, excluding __all__. Reads use global symbol references in the module or its child scopes. Counts by name cannot detect an earlier overwritten value.',
        caution='Observed references do not prove reachability. Attribute reads may belong to another class. Nested names are conservatively checked across scopes. String keys, external callers, dynamic dispatch and side effects can make apparently unread code necessary. No removal follows automatically.')
    json.dump(dict(method=meta,**reports),sys.stdout,indent=2,ensure_ascii=False,allow_nan=False)
    print()


if __name__ == '__main__':
    main()
