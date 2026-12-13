"""Build an evaluation arm between the source and fork_2 v17: the source text plus chosen classes of v17's changes.

Both files are read as text and parsed; neither is imported or run. Every function v17 changed belongs to exactly
one class (below). An arm takes v17's version of every changed function of its classes, the source's version of
all others, and then whatever v17-only functions and constants those versions name (helpers pulled in by need, to a
fixed point). A helper has no effect until something calls it, so the classes alone decide the behaviour.

Classes:
  G  the spend guard (the team's cost rule)                     T  tool schemas, model-output JSON, store reply flags
  Q  request reading: per-item budget and pick, brief checks    I  interview: plan inputs, lead, lane order, grounding
  P  record reading: value matching, proof of a need, near gap  E  end path: code decisions at check, buy, decline
     and the category key                                          and the approval gate

Checks made on every arm: it compiles; each function equals the source's or v17's by syntax tree (docstrings
aside); every name and self-attribute its v17 functions use resolves in the arm; no v17 function calls a function
kept from the source with more arguments than the source's version takes. With all six classes the arm must equal
v17 function for function and constant for constant.

A class can also be taken in part: after the classes, name single changed functions of other classes to add
(--add), and the changed prompts that go with them (--prompts). The same checks run, so a part that needs state or
helpers of the rest of its class fails loudly instead of building.

usage: python3 -I -B build_arm.py CLASSES OUT_PATH [--add NAME,NAME,...] [--prompts NAME,...]
       e.g.  build_arm.py GTQ arms/arm_gtq.py
             build_arm.py GTQ arms/arm_gtq_ia.py --add Interview._state,Interview.set_lanes,Interview.next_ask,Interview.reorder_lane
"""
import ast
import hashlib
import sys

F = '/work/_tensor/oro/private/oro/forks/fork_2/'
SOURCE, FORK = F + 'control/agent_v8.py', F + 'agent_v17.py'
CHANGED = {
    'G': ['_Limits.set_times', 'Runtime.start_counts', 'Runtime.heavy_guess', 'Runtime.think', 'Runtime.note_usage', 'Runtime.failed_call',
          'Request.start_forbid', 'Interview.ask_for_plan', 'Chains.trail_models', 'Ending.dear_review', 'Loom._state', 'Loom.run', 'Loom.turns'],
    'T': ['_cart_refused', '_braced_obj', '_shape', '_shape_inside', 'Runtime.read_tools'],
    'Q': ['Item.__init__', 'Request.read_budget', 'Request.read_process', 'Request.items_of_brief', 'Request.merge_twins', 'Request.ask_brief',
          'Request.reread_brief', 'Request.brief_entries'],
    'I': ['CatalogRows._state', 'CatalogRows.table_of', 'Interview._state', 'Interview.set_lanes', 'Interview.next_ask', 'Interview.reorder_lane',
          'Interview.plan_lanes', 'Interview.lanes_in_order', 'Interview.hear'],
    'P': ['_near_holds', '_words_held', 'CatalogRows.category_key', 'CatalogRows.better_key', 'SearchRank.near_need', 'SearchRank.near_gap',
          'SearchRank.near_hold', 'CartFit.missing_items', 'CartFit.states_needs', 'CartFit.states_value'],
    'E': ['SearchDepth.decline_hold', 'CartGate._state', 'CartGate.gate', 'CartCheck.check_cart', 'CartCheck.check_prompt', 'CartFill.plan_holds',
          'CartFill.complete_cart', 'Ending._state', 'Ending.late_review', 'Ending.finish', 'Ending.whole_cart', 'Loom.call_reply', 'Loom.buy_holds',
          'Loom.end_episode'],
}
DOC_ONLY = ['SearchDepth.judged_repair_plan', 'SearchDepth.refused_again']      # v17 only dropped the docstring: the source's text is kept
PROMPTS = {'Q': ['BRIEF'], 'I': ['PLAN'], 'E': ['CHECK']}                         # changed constants, by class
REGISTERED = {'Q': ['brief.again', 'brief.check']}                                # call kinds v17 registers, by class
GUARD_NEW = ['_chars', 'Runtime.call_guess', 'Runtime.heavy_plan_fits', 'Runtime.fits', 'Runtime.key_spent', 'Runtime.affordable_tokens',
             'Runtime.note_rates', 'Loom.scale_calls']                             # the guard's new functions are taken whole with G


def parse(text):
    tree = ast.parse(text)
    funcs, consts, classes = {}, {}, {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs[prefix + child.name] = child
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                classes[prefix + child.name] = child
                walk(child, prefix + child.name + '.')
    walk(tree, '')
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                if isinstance(t, ast.Name):
                    consts[t.id] = node
    return tree, funcs, consts, classes


def span(node):
    return min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])]), node.end_lineno


def bare(node):
    node = ast.parse(ast.unparse(node)).body[0]
    if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], 'value', None), ast.Constant) and isinstance(node.body[0].value.value, str):
        node.body = node.body[1:] or [ast.Pass()]
    return ast.dump(node)


def uses(node):
    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    attrs = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}
    return names, attrs


classes_in = sys.argv[1].upper()
assert set(classes_in) <= set(CHANGED) and 'G' in classes_in, 'classes are letters of GTQIPE and must hold G'
extra_take, extra_prompts = [], []
for flag, into in (('--add', extra_take), ('--prompts', extra_prompts)):
    if flag in sys.argv:
        into += [x for x in sys.argv[sys.argv.index(flag) + 1].split(',') if x]
assert all(any(n in group for c, group in CHANGED.items() if c not in classes_in) for n in extra_take), 'an added function must be a changed function of a class not taken whole'
assert all(any(k in group for c, group in PROMPTS.items() if c not in classes_in) for k in extra_prompts), 'an added prompt must be a changed prompt of a class not taken whole'
src_text, fork_text = open(SOURCE).read(), open(FORK).read()
src_lines, fork_lines = src_text.split('\n'), fork_text.split('\n')
stree, sf, sc, scl = parse(src_text)
ftree, ff, fc, fcl = parse(fork_text)
all_changed = sorted(n for n in sf if n in ff and bare(sf[n]) != bare(ff[n]))
assert all_changed == sorted(n for group in CHANGED.values() for n in group), set(all_changed) ^ {n for g in CHANGED.values() for n in g}
assert sorted(n for n in sf if n in ff and ast.dump(sf[n]) != ast.dump(ff[n]) and bare(sf[n]) == bare(ff[n])) == sorted(DOC_ONLY)
fork_only = [n for n in ff if n not in sf]
fork_only_consts = [k for k in fc if k not in sc]

take = [n for c in classes_in for n in CHANGED[c]] + extra_take
new = list(GUARD_NEW)
consts = []
prompts = [k for c in classes_in for k in PROMPTS.get(c, [])] + extra_prompts
methods_by_short = {}
for n in fork_only:
    methods_by_short.setdefault(n.split('.')[-1], []).append(n)
changed_now = True
while changed_now:      # pull in the v17-only functions and constants that the taken text names, to a fixed point
    changed_now = False
    for n in take + new:
        names, attrs = uses(ff[n])
        for k in names:
            if k in fork_only_consts and k not in consts:
                consts.append(k)
                changed_now = True
            if k in ff and k not in sf and k not in new and '.' not in k:
                new.append(k)
                changed_now = True
        for a in attrs:
            for full in methods_by_short.get(a, []):
                if '.' in full and full not in new and full.count('.') == 1:
                    new.append(full)
                    changed_now = True
    for k in list(consts) + prompts:    # constants may name other new constants
        for sub in ast.walk(fc[k]):
            if isinstance(sub, ast.Name) and sub.id in fork_only_consts and sub.id not in consts:
                consts.append(sub.id)
                changed_now = True
new_nested = [n for n in fork_only if n.count('.') == 2 and n.rsplit('.', 1)[0] in new]   # functions nested in pulled functions come with them


def fork_text_of(node):
    a, b = span(node)
    return fork_lines[a - 1:b]


edits = []
for n in take:
    a, b = span(sf[n])
    edits.append([a, b, fork_text_of(ff[n])])
for n in sorted(new, key=lambda n: ff[n].lineno):
    if '.' in n:
        cls = n.split('.')[0]
        last = max((span(node)[1] for name, node in sf.items() if name.startswith(cls + '.') and name.count('.') == 1), default=scl[cls].end_lineno)
        edits.append([last + 1, last, [''] + fork_text_of(ff[n])])
    else:
        end = span(sf['_words_held'])[1]
        edits.append([end + 1, end, ['', ''] + fork_text_of(ff[n]) + ['']])
heavy = sc['HEAVY']
block = []
for k in sorted(consts, key=lambda k: fc[k].lineno):
    block += fork_lines[fc[k].lineno - 1:fc[k].end_lineno]
if block:
    edits.append([heavy.end_lineno + 1, heavy.end_lineno, block])
for k in prompts:
    edits.append([sc[k].lineno, sc[k].end_lineno, fork_lines[fc[k].lineno - 1:fc[k].end_lineno]])
kinds = [k for c in classes_in for k in REGISTERED.get(c, [])]
if kinds:
    reg_src = {n.value.args[0].value: n for n in stree.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == '_register'}
    reg_fork = {n.value.args[0].value: n for n in ftree.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, 'id', '') == '_register'}
    at = reg_src['brief'].end_lineno
    lines = []
    for k in kinds:
        lines += fork_lines[reg_fork[k].lineno - 1:reg_fork[k].end_lineno]
    edits.append([at + 1, at, lines])
need_collections = any('collections' in uses(ff[n])[0] for n in take + new)
if need_collections and 'import collections' not in src_text:
    first = next(n for n in stree.body if isinstance(n, ast.Import))
    edits.append([first.lineno, first.lineno - 1, ['import collections']])
out = list(src_lines)
for a, b, lines in sorted(edits, key=lambda e: (-e[0], -e[1])):
    out[a - 1:b] = lines
text = '\n'.join(out)
compile(text, 'arm', 'exec')

# ---- checks
atree, af, ac, _ = parse(text)
for n in af:
    if n in sf and n in ff:
        want = ff[n] if n in take else sf[n]
        assert bare(af[n]) == bare(want), ('function is neither as wanted', n)
    elif n in ff:
        assert bare(af[n]) == bare(ff[n]), n
    else:
        assert bare(af[n]) == bare(sf[n]), n
assert not [n for n in sf if n not in af], 'a source function is missing'
for k, node in ac.items():
    if node.value is None:
        continue
    want = fc[k] if (k in prompts or k not in sc) else sc[k]
    assert ast.dump(node.value) == ast.dump(want.value), ('constant', k)
taken_nodes = [af[n] for n in take + new + new_nested if n in af]
names = set().union(*[uses(n)[0] for n in taken_nodes]) if taken_nodes else set()
defined = set(ac) | {n for n in af if '.' not in n} | {c.name for c in atree.body if isinstance(c, ast.ClassDef)} | set(dir(__builtins__)) \
    | {a.asname or a.name.split('.')[0] for n in atree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
local = {a.arg for n in taken_nodes for a in ast.walk(n) if isinstance(a, ast.arg)} | {t.id for n in taken_nodes for t in ast.walk(n) if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)} \
    | {d.name for n in taken_nodes for d in ast.walk(n) if isinstance(d, (ast.FunctionDef, ast.Lambda)) and hasattr(d, 'name')}
unknown = sorted(names - defined - local)
self_attrs = sorted({n.attr for node in taken_nodes for n in ast.walk(node) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self'})
methods = {n.split('.')[-1] for n in af}
set_attrs = {t.attr for n in ast.walk(atree) if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) for t in ast.walk(n) if isinstance(t, ast.Attribute) and isinstance(t.ctx, ast.Store)}
missing = [a for a in self_attrs if a not in methods and a not in set_attrs and not a.startswith('__')]


def arity(node):
    a = node.args
    return len(a.args) - (1 if a.args and a.args[0].arg == 'self' else 0), bool(a.vararg), {x.arg for x in a.args + a.kwonlyargs}, bool(a.kwarg)


sig_changed = {n for n in sf if n in ff and ast.dump(sf[n].args) != ast.dump(ff[n].args)}
kept_old = {n.split('.')[-1]: n for n in sig_changed if n not in take}
clashes = []
for node in taken_nodes:
    for call in ast.walk(node):
        if isinstance(call, ast.Call):
            f = call.func
            short = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if short in kept_old:
                most, star, known, kw = arity(sf[kept_old[short]])
                if (len(call.args) > most and not star) or any(k.arg and k.arg not in known and not kw for k in call.keywords):
                    clashes.append((node.name, kept_old[short]))
assert not unknown, ('names that resolve nowhere', unknown)
assert not missing, ('self attributes never set', missing)
assert not clashes, ('calls with arguments the kept source version does not take', sorted(set(clashes)))
if set(classes_in) == set(CHANGED):
    left_out = sorted(n for n in ff if n not in af)
    extra = sorted(n for n in af if n not in ff)
    print(f'full arm against v17: v17 functions not in the arm {left_out}; arm functions not in v17 (the source-only ones) {extra}')
    assert not left_out and extra == sorted(n for n in sf if n not in ff), 'the full arm must hold every v17 function and only the source-only ones besides'
    assert all(bare(af[n]) == bare(ff[n]) for n in ff if n not in DOC_ONLY), 'the full arm must equal v17 function for function'
    assert all(ast.dump(ac[k].value) == ast.dump(fc[k].value) for k in fc if fc[k].value is not None), 'constants differ from v17'
    assert sorted(k for k in fc if k not in ac) == [], sorted(k for k in fc if k not in ac)
open(sys.argv[2], 'w').write(text)
data = text.encode()
print(f"arm {classes_in}: functions {len(af)} (v17 versions of {len(take)} changed, {len(new) + len(new_nested)} v17-only pulled in, of {len(fork_only)}); "
      f"v17-only constants {len(consts)} of {len(fork_only_consts)}; prompts from v17 {prompts}; bytes {len(data)}; sha256 {hashlib.sha256(data).hexdigest()}")
