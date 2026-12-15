"""Infer the write semantics of every cart-write tool in the race bodies of races 50-54, by a fixed rule, so that a
replay harness can give a receipt checker the right expectation for each recorded cart write.

Race bodies carry no tool schemas. Everything below is read from the recorded calls (tool name, arguments, answer)
and nothing else; no model, API or network is used. The rule is stated in README.md (section "The rule") and is
fixed before any v6 run.

usage (run from /work/_tensor/oro):
    python3 -I -B private/oro/forks/fork_3/analysis/v6-build/race_check/infer_tool_semantics.py \
        > private/oro/forks/fork_3/analysis/v6-build/race_check/tool_semantics.out
The JSON table is written to tool_semantics.json next to this script (or to the path given as the only argument).

Steps (each a function below):
1. inventory(): every (race, world, tool): argument forms, string vocabularies, answers.
2. classify(): cart-write tools (shape whole or single; id, count and mode keys), excluded candidates with a reason,
   and the world's cart view (a no-argument tool whose answers list line objects).
3. calibrate(): for each tool whose answers list line objects, the key of the line object that holds the count
   (the integer key that equals the written count on first writes of a listing in an episode; carts start empty,
   which is checked) and the key of the list that holds the lines.
4. evidence(): per write, the prior count (last observed), the count after (the write's own answer, and the next
   cart view before any other write), and the evidence classes below; per tool, the verdicts.
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

PID = re.compile(r'p-[0-9a-f]{12}')
RACES = [
    ('50', ['harvest/race50-2026-12-11/raw']),
    ('51', ['harvest/race51-2026-12-12/raw']),
    ('52', ['harvest/race52-2026-12-13/raw', 'harvest/race52-2026-12-13/raw2']),
    ('53', ['local-runs/wesley-2026-12-14/race53/raw']),
    ('54', ['local-runs/wesley-2026-12-15/race54/raw']),
]
# Mode words, classified by the first word of the value (lower case, split on anything but letters).
ADD_WORDS = {'add', 'append', 'insert', 'plus', 'increase', 'increment', 'put', 'push', 'include', 'more', 'raise',
             'attach', 'stash', 'hold', 'place'}
REMOVE_WORDS = {'remove', 'delete', 'discard', 'minus', 'decrease', 'decrement', 'release', 'drop', 'subtract',
                'take', 'less', 'reduce', 'lower', 'detach', 'clear', 'pop', 'withdraw', 'unset', 'erase'}
SET_WORDS = {'set', 'replace', 'assign', 'overwrite', 'update'}
SHARE_SHAPE = 0.5          # a tool takes a shape when at least this share of its calls has it
SHARE_VIEW_NOARGS = 0.9    # a cart view is called with no arguments in at least this share of its calls
SHARE_VIEW_LINES = 0.5     # and its answers list line objects in at least this share of its calls
MAX_MODE_VALUES = 10       # a mode argument takes at most this many distinct values
MIN_CALIBRATION = 0.9      # a count key must equal the written count on at least this share of first writes
MIN_EVIDENCE = 5           # a set/add verdict needs at least this much evidence of either kind
MIN_SHARE_VERDICT = 0.95   # and the larger kind must be at least this share of the evidence
LOW_EVIDENCE = 20          # verdicts on less evidence than this are marked low


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def is_pid(v):
    return isinstance(v, str) and PID.fullmatch(v) is not None


def word_class(value):
    words = re.findall(r'[a-z]+', str(value).lower())
    if not words:
        return None
    if words[0] in ADD_WORDS:
        return 'add'
    if words[0] in REMOVE_WORDS:
        return 'remove'
    if words[0] in SET_WORDS:
        return 'set'
    return None


def line_id(node):
    """The listing id of a line object: a dict with exactly one listing-id value and at least one integer value."""
    if not isinstance(node, dict):
        return None
    ids = [v for v in node.values() if is_pid(v)]
    if len(ids) == 1 and any(is_int(v) for v in node.values()):
        return ids[0]
    return None


def line_objects(node, out=None, in_list=False):
    """(line object, whether it sits in a list) for every line object in an answer, at any depth."""
    out = [] if out is None else out
    if isinstance(node, dict):
        if line_id(node):
            out.append((node, in_list))
            return out
        for v in node.values():
            line_objects(v, out, False)
    elif isinstance(node, list):
        for v in node:
            line_objects(v, out, True)
    return out


def line_list_keys(node, out=None):
    """Keys whose value is a list holding line objects (empty lists too, as None-marked keys)."""
    out = collections.Counter() if out is None else out
    if isinstance(node, dict):
        if line_id(node):
            return out
        for k, v in node.items():
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any(line_id(x) for x in v):
                out[k] += 1
            else:
                line_list_keys(v, out)
    return out


def lists_under(node, key, out=None):
    out = [] if out is None else out
    if isinstance(node, dict) and not line_id(node):
        for k, v in node.items():
            if k == key and isinstance(v, list):
                out.append(v)
            elif isinstance(v, dict):
                lists_under(v, key, out)
    return out


def true_flag(node, depth=0):
    if node is True:
        return True
    if depth >= 3:
        return False
    if isinstance(node, dict):
        return any(true_flag(v, depth + 1) for v in node.values())
    if isinstance(node, list):
        return any(true_flag(v, depth + 1) for v in node)
    return False


def only_text(node):
    if isinstance(node, str):
        return True
    if isinstance(node, dict):
        return bool(node) and all(only_text(v) for v in node.values())
    if isinstance(node, list):
        return all(only_text(v) for v in node)
    return False


def episodes():
    for race, dirs in RACES:
        for raw in dirs:
            for path in sorted(glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))):
                with gzip.open(path) as stream:
                    body = json.load(stream).get('body') or {}
                world = str(body.get('family'))[:12]
                calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
                yield race, raw, world, calls


# ---------------------------------------------------------------------------------------------------------------- 1
def inventory():
    inv = collections.defaultdict(lambda: {
        'calls': 0, 'no_args': 0, 'names_id': 0, 'top_id': 0, 'top_id_int': 0, 'top_id_mode': 0, 'line_list': 0,
        'empty_list': 0, 'bare_id_list': 0, 'answers_with_lines': 0, 'answer_ids': 0,
        'top_id_keys': collections.Counter(), 'top_int_keys': collections.Counter(),
        'line_list_keys': collections.Counter(), 'line_id_keys': collections.Counter(),
        'line_int_keys': collections.Counter(), 'strings': collections.defaultdict(collections.Counter)})
    files = collections.Counter({raw: 0 for _, dirs in RACES for raw in dirs})
    worlds = collections.Counter()
    for race, raw, world, calls in episodes():
        files[raw] += 1
        worlds[(race, world)] += 1
        for c in calls:
            row = inv[(race, world, str(c.get('tool_name')))]
            args = c.get('args') if isinstance(c.get('args'), dict) else {}
            row['calls'] += 1
            row['no_args'] += not args
            top_ids = [k for k, v in args.items() if is_pid(v)]
            top_ints = [k for k, v in args.items() if is_int(v)]
            modes = [k for k, v in args.items() if isinstance(v, str) and not is_pid(v) and word_class(v)]
            lists = [k for k, v in args.items() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)
                     and any(line_id(x) or any(is_pid(y) for y in x.values()) for x in v)]
            bare = [k for k, v in args.items() if isinstance(v, list) and any(is_pid(x) for x in v)]
            row['names_id'] += bool(top_ids or lists or bare)
            row['top_id'] += bool(top_ids)
            row['top_id_int'] += bool(top_ids and top_ints)
            row['top_id_mode'] += bool(top_ids and modes)
            row['line_list'] += bool(lists)
            row['empty_list'] += any(isinstance(v, list) and not v for v in args.values())
            row['bare_id_list'] += bool(bare)
            row['top_id_keys'].update(top_ids)
            row['top_int_keys'].update(top_ints)
            row['line_list_keys'].update(lists)
            for k in lists:
                for x in args[k]:
                    if isinstance(x, dict):
                        row['line_id_keys'].update(kk for kk, vv in x.items() if is_pid(vv) or isinstance(vv, str))
                        row['line_int_keys'].update(kk for kk, vv in x.items() if is_int(vv))
            for k, v in args.items():
                if isinstance(v, str) and not is_pid(v):
                    row['strings'][k][v[:40]] += 1
            obs = c.get('observation')
            row['answers_with_lines'] += bool(line_objects(obs))
            row['answer_ids'] += len(set(PID.findall(json.dumps(obs))) - set(PID.findall(json.dumps(args))))
    return inv, files, worlds


# ---------------------------------------------------------------------------------------------------------------- 2
def classify(inv):
    tools, excluded, views = {}, {}, {}
    for (race, world, tool), r in sorted(inv.items()):
        n = r['calls']
        mode_key, mode_values = None, {}
        for k, vals in r['strings'].items():
            classed = sum(c for v, c in vals.items() if word_class(v))
            if len(vals) <= MAX_MODE_VALUES and classed >= SHARE_SHAPE * n:
                mode_key = k
                mode_values = {v: {'calls': c, 'class': word_class(v) or 'unclassified'} for v, c in vals.most_common()}
        if r['line_list'] >= SHARE_SHAPE * n:
            id_key = next((k for k, _ in r['line_id_keys'].most_common() if k not in r['line_int_keys']), None)
            int_keys = list(r['line_int_keys'])
            tools[(race, world, tool)] = {
                'shape': 'whole', 'list_key': r['line_list_keys'].most_common(1)[0][0], 'id_key': id_key,
                'count_key': int_keys[0] if len(int_keys) == 1 else None, 'mode_key': None, 'mode_values': {},
                'calls': n, 'calls_with_line_list': r['line_list'], 'calls_with_empty_list': r['empty_list']}
        elif r['top_id'] >= SHARE_SHAPE * n and (r['top_id_int'] + r['top_id_mode']) >= SHARE_SHAPE * n:
            int_keys = list(r['top_int_keys'])
            tools[(race, world, tool)] = {
                'shape': 'single', 'list_key': None, 'id_key': r['top_id_keys'].most_common(1)[0][0],
                'count_key': r['top_int_keys'].most_common(1)[0][0] if int_keys else None,
                'count_key_candidates': int_keys, 'mode_key': mode_key, 'mode_values': mode_values,
                'calls': n, 'calls_with_id_and_count': r['top_id_int'], 'calls_with_id_and_mode': r['top_id_mode']}
        elif r['names_id']:
            mean_ids = r['answer_ids'] / n
            vocab = {k: dict(v.most_common(4)) for k, v in r['strings'].items() if len(v) <= MAX_MODE_VALUES}
            if r['bare_id_list'] >= SHARE_SHAPE * n:
                why = 'takes a bare list of listing ids (comparison); never an integer count or a mode word'
            elif r['names_id'] < SHARE_SHAPE * n and mean_ids >= 1:
                why = (f"names a listing id in only {r['names_id']} of {n} calls (an id typed into a free-text"
                       f" field); answers list {mean_ids:.1f} other listings per call (search)")
            elif r['names_id'] < SHARE_SHAPE * n and vocab:
                why = (f"names a listing id in {r['names_id']} of {n} calls, never with an integer count or an"
                       f" add/remove/set word; its small-vocabulary argument {vocab} is a checkout/decline choice")
            elif not r['top_id_int'] and not r['top_id_mode']:
                why = 'names one listing id with no integer count and no add/remove/set word (detail view)'
            else:
                why = f"names a listing id with an integer in only {r['top_id_int']} of {n} calls"
            excluded[(race, world, tool)] = {
                'calls': n, 'calls_naming_id': r['names_id'], 'calls_with_id_and_integer': r['top_id_int'],
                'calls_with_id_and_mode_word': r['top_id_mode'], 'mean_other_listings_in_answer': round(mean_ids, 1),
                'reason': why}
        if (r['no_args'] >= SHARE_VIEW_NOARGS * n and r['answers_with_lines'] >= SHARE_VIEW_LINES * n
                and r['names_id'] < SHARE_SHAPE * n):
            views.setdefault((race, world), []).append({'tool': tool, 'calls': n, 'no_arg_calls': r['no_args'],
                                                        'answers_with_lines': r['answers_with_lines']})
    return tools, excluded, views


def parse_write(spec, args):
    """The write's lines: [(listing id, count or None)], its mode class, and whether the count was stated."""
    if spec['shape'] == 'whole':
        value = args.get(spec['list_key'])
        if not isinstance(value, list):
            return None
        lines, bad = [], 0
        for x in value:
            ok = isinstance(x, dict) and is_pid(x.get(spec['id_key'])) and is_int(x.get(spec['count_key']))
            if ok:
                lines.append((x[spec['id_key']], x[spec['count_key']]))
            else:
                bad += 1
        return {'lines': lines, 'bad_lines': bad, 'mode': None, 'stated': True, 'empty': not value}
    pid = args.get(spec['id_key'])
    if not is_pid(pid):
        return None
    count = args.get(spec['count_key']) if spec['count_key'] else None
    mode = word_class(args.get(spec['mode_key'])) if spec['mode_key'] else None
    if spec['mode_key'] and mode is None:
        mode = 'unclassified'
    return {'lines': [(pid, count if is_int(count) else None)], 'bad_lines': 0, 'mode': mode,
            'stated': is_int(count), 'empty': False}


def world_sequences(tools, views):
    """Per world, per episode: the calls of its cart-write tools and its cart view, in order."""
    by_world = collections.defaultdict(list)
    writers = collections.defaultdict(set)
    for (race, world, tool) in tools:
        writers[(race, world)].add(tool)
    viewers = {k: {v['tool'] for v in vs} for k, vs in views.items()}
    for race, raw, world, calls in episodes():
        keep = writers.get((race, world), set()) | viewers.get((race, world), set())
        seq = []
        for i, c in enumerate(calls):
            tool = str(c.get('tool_name'))
            if tool in keep:
                args = c.get('args') if isinstance(c.get('args'), dict) else {}
                seq.append((i, tool, 'write' if tool in writers[(race, world)] else 'view', args, c.get('observation')))
        by_world[(race, world)].append(seq)
    return by_world


# ---------------------------------------------------------------------------------------------------------------- 3
def calibrate(tools, views, by_world):
    """For each answering tool (a write tool's own answers, the cart view's answers): list key and count key."""
    cal = {}
    for (race, world), eps in by_world.items():
        specs = {t: s for (r, w, t), s in tools.items() if (r, w) == (race, world)}
        match = collections.defaultdict(collections.Counter)
        total = collections.Counter()
        list_keys = collections.defaultdict(collections.Counter)
        first_view = collections.Counter()
        for seq in eps:
            written, pending, any_write, first_done = set(), [], False, False
            for _, tool, kind, args, obs in seq:
                list_keys[tool].update(line_list_keys(obs))
                if kind == 'view':
                    if not any_write and not first_done:
                        first_view['non-empty' if line_objects(obs) else 'empty'] += 1
                        first_done = True
                    for pid, n in pending:
                        for line, _ in line_objects(obs):
                            if line_id(line) == pid:
                                total[tool] += 1
                                for k, v in line.items():
                                    if is_int(v):
                                        match[tool][k] += v == n
                    pending = []
                    continue
                any_write = True
                w = parse_write(specs[tool], args)
                pending = []
                if not w:
                    continue
                fresh = [(p, n) for p, n in dict(w['lines']).items()
                         if p not in written and is_int(n) and n > 0 and w['mode'] in (None, 'add')]
                own = {line_id(line): line for line, _ in line_objects(obs)}
                for p, n in fresh:
                    if p in own:
                        total[tool] += 1
                        for k, v in own[p].items():
                            if is_int(v):
                                match[tool][k] += v == n
                pending = fresh
                written.update(p for p, _ in w['lines'])
        for tool in set(total) | set(list_keys):
            best = match[tool].most_common(1)
            rate = best[0][1] / total[tool] if best and total[tool] else 0.0
            cal[(race, world, tool)] = {
                'count_key': best[0][0] if best and rate >= MIN_CALIBRATION else None,
                'count_key_match': f'{best[0][1]}/{total[tool]}' if best else '0/0',
                'list_key': list_keys[tool].most_common(1)[0][0] if list_keys[tool] else None}
        cal[(race, world, '#first_view')] = dict(first_view)
    return cal


def read_answer(obs, c):
    """('cart', {id: count}) when the answer lists the cart under its list key; ('lines', {id: count}) for line
    objects outside such a list; ('none', {}) otherwise."""
    if not c or not c.get('count_key'):
        return 'none', {}
    if c.get('list_key'):
        found = lists_under(obs, c['list_key'])
        if found:
            cart = {}
            for lst in found:
                for x in lst:
                    p = line_id(x)
                    if p and is_int(x.get(c['count_key'])):
                        cart[p] = x[c['count_key']]
            return 'cart', cart
    lines = {}
    for line, _ in line_objects(obs):
        if is_int(line.get(c['count_key'])):
            lines[line_id(line)] = line[c['count_key']]
    return ('lines', lines) if lines else ('none', {})


def answer_form(obs, c, written):
    lines = line_objects(obs)
    if c and c.get('list_key') and lists_under(obs, c['list_key']) and not lines:
        return 'lines: empty cart'
    if lines:
        named = [line for line, _ in lines if line_id(line) in written] or [line for line, _ in lines]
        key = (c or {}).get('count_key')
        firsts = {next(k for k, v in line.items() if is_int(v)) for line in named}
        in_list = any(il for _, il in lines)
        where = 'cart list' if in_list else 'one line object'
        if key and firsts == {key}:
            return f'lines with counts ({where})'
        return f'lines with another number first ({where})'
    if true_flag(obs):
        return 'flag'
    if only_text(obs):
        return 'status text'
    return 'other'


# ---------------------------------------------------------------------------------------------------------------- 4
def evidence(tools, views, by_world, cal):
    out = {}
    for (race, world), eps in by_world.items():
        view_tools = [v['tool'] for v in views.get((race, world), [])]
        specs = {t: s for (r, w, t), s in tools.items() if (r, w) == (race, world)}
        stats = {t: collections.defaultdict(collections.Counter) for t in specs}
        for seq in eps:
            obs_count = {}      # id -> last observed count, or None once a write made it unknown
            written = set()
            pending = []        # write records waiting for the next cart view
            chain = {}          # id -> (count before the chain, [counts written since]) for single count writes
            for _, tool, kind, args, obs in seq:
                if kind == 'view':
                    got, cart = read_answer(obs, cal.get((race, world, tool)))
                    if got != 'cart':
                        continue
                    for rec in pending:
                        rec['after_view'] = {p: cart.get(p, 0) for p in rec['ids']}
                        if rec['cart_after'] is None:
                            rec['cart_after'] = cart
                        finish(rec, stats[rec['tool']])
                    pending = []
                    for p in list(obs_count):
                        obs_count[p] = cart.get(p, 0)
                    obs_count.update(cart)
                    continue
                for rec in pending:
                    finish(rec, stats[rec['tool']])
                pending = []
                spec = specs[tool]
                w = parse_write(spec, args)
                st = stats[tool]
                st['calls']['all'] += 1
                if not w:
                    st['calls']['unreadable arguments'] += 1
                    continue
                c = cal.get((race, world, tool))
                ids = [p for p, _ in w['lines']]
                form = answer_form(obs, c, set(ids))
                st['answer_form'][form] += 1
                wanted = dict(w['lines'])  # a listing named twice: the last count is kept (checked below)

                def prior_of(p):
                    if p in obs_count:
                        return obs_count[p]
                    return 0 if p not in written else None
                dropped = [p for p, v in obs_count.items() if v and p not in wanted] if spec['shape'] == 'whole' else []
                rec = {'tool': tool, 'shape': spec['shape'], 'mode': w['mode'], 'stated': w['stated'],
                       'lines': w['lines'], 'wanted': wanted, 'empty': w['empty'], 'form': form,
                       'prior': {p: prior_of(p) for p in list(wanted) + dropped}, 'dropped': dropped,
                       'ids': list(wanted) + dropped, 'after_own': None, 'after_view': None, 'cart_after': None,
                       'has_view': bool(view_tools)}
                if spec['shape'] == 'single':
                    pid, n = w['lines'][0]
                    if w['mode'] in (None, 'add') and w['stated'] and n > 0 and form != 'status text':
                        if rec['prior'][pid] is not None:
                            chain[pid] = (rec['prior'][pid], [n])
                        elif pid in chain:
                            chain[pid] = (chain[pid][0], chain[pid][1] + [n])
                    else:
                        chain.pop(pid, None)
                    rec['chain'] = chain.get(pid)
                got, data = read_answer(obs, c)
                if got == 'cart':
                    rec['after_own'] = {p: data.get(p, 0) for p in rec['ids']}
                    rec['cart_after'] = data
                elif got == 'lines' and any(p in data for p in rec['ids']):
                    rec['after_own'] = {p: data[p] for p in rec['ids'] if p in data}
                # what is known after the write
                if spec['shape'] == 'whole':
                    for p in list(obs_count):
                        obs_count[p] = None
                for p in wanted:
                    obs_count[p] = None
                if got == 'cart':
                    for p in list(obs_count):
                        obs_count[p] = data.get(p, 0)
                    obs_count.update(data)
                elif got == 'lines':
                    obs_count.update(data)
                written.update(wanted)
                pending.append(rec)
            for rec in pending:
                finish(rec, stats[rec['tool']])
        for tool, st in stats.items():
            out[(race, world, tool)] = st
    return out


def finish(rec, st):
    """Class one write by its prior and its count after (own answer first, else the next cart view)."""
    if rec['form'] == 'status text':
        st['calls']['status-text answer (store error; not evidence)'] += 1
        return
    own, view = rec['after_own'] or {}, rec['after_view'] or {}
    for p in rec['ids']:
        if p in own and p in view:
            st['own answer vs next view']['agree' if own[p] == view[p] else 'disagree'] += 1
    after = {p: own.get(p, view.get(p)) for p in rec['ids']}
    source = ('own answer' if rec['after_own'] is not None else 'next view' if rec['after_view'] is not None
              else None)
    if rec['shape'] == 'whole':
        finish_whole(rec, st, after, source, view)
        return
    (pid, n), = rec['lines']
    prior, now = rec['prior'][pid], after.get(pid)
    mode = rec['mode'] or 'none'
    ev = st[f'mode {mode}']
    ev['writes'] += 1
    if now is None:
        ev['count after not observed'] += 1
        return
    ev[f'count after from {source}'] += 1
    if mode == 'remove':
        tag = 'units stated' if rec['stated'] else 'units omitted'
        ev[f'removal ({tag}): ' + ('partial, count after > 0' if now > 0 else 'full, count after 0')] += 1
        if prior is None:
            ev['removal: prior unknown'] += 1
            return
        if prior == 0:
            ev['removal: prior 0 (nothing held)'] += 1
            return
        if rec['stated'] and n >= prior:
            ev['removal (units stated), units >= prior: ' + ('line gone' if now == 0 else 'other')] += 1
        elif rec['stated']:
            ev['removal (units stated), units < prior: ' + (
                'after = prior - units' if now == prior - n else 'line gone' if now == 0
                else 'unchanged' if now == prior else 'other')] += 1
        elif prior == 1:
            ev['removal (units omitted), prior 1: ' + ('line gone' if now == 0 else 'other')] += 1
        else:
            ev['removal (units omitted), prior >= 2: ' + (f'drop {prior - now}' if now else 'line gone')] += 1
        return
    # count semantics: no mode, or an add-like (or set-like) mode
    if not rec['stated']:
        if prior is not None:
            ev[f'count omitted: after - prior = {now - prior}'] += 1
        else:
            ev['count omitted: prior unknown'] += 1
        return
    if rec.get('chain') and len(rec['chain'][1]) >= 2:
        start, ns = rec['chain']
        ev['chain (several writes, one view): ' + (
            'set evidence (after = last n)' if now == ns[-1] else 'add evidence (after = start + sum n)'
            if now == start + sum(ns) else 'other')] += 1
    if prior is None:
        ev['prior unknown'] += 1
    elif prior == 0:
        ev['prior 0: after = n' if now == n else 'prior 0: other'] += 1
    elif n == 0:
        ev['count 0, prior > 0: line gone (set evidence)' if now == 0
           else 'count 0, prior > 0: unchanged (add evidence)' if now == prior else 'count 0, prior > 0: other'] += 1
    elif now == n:
        ev['set evidence (after = n, prior > 0)'] += 1
    elif now == prior + n:
        ev['add evidence (after = prior + n, prior > 0)'] += 1
    elif now == prior:
        ev['unchanged (refused or no-op)'] += 1
    else:
        ev['other'] += 1


def finish_whole(rec, st, after, source, view):
    ev = st['whole']
    ev['writes'] += 1
    if source is None:
        ev['count after not observed'] += 1
        return
    ev[f'count after from {source}'] += 1
    if rec['empty']:
        ev['empty list: cart empty after' if not any((rec['cart_after'] or {}).values()) else 'empty list: other'] += 1
    counts = collections.defaultdict(list)
    for p, n in rec['lines']:
        counts[p].append(n)
    conflicting = {p: ns for p, ns in counts.items() if len(set(ns)) > 1 and after.get(p) is not None}
    for p, ns in conflicting.items():
        got = after[p]
        ev['repeated id, conflicting counts (per id): after = ' + (
            'last' if got == ns[-1] else 'first' if got == ns[0] else 'sum' if got == sum(ns) else 'other')] += 1
    if conflicting:
        ev['repeated id, conflicting counts (per write): ' + (
            'every such id after = last' if all(after[p] == ns[-1] for p, ns in conflicting.items())
            else 'some id not last')] += 1
    for p, n in rec['wanted'].items():
        prior, now = rec['prior'][p], after.get(p)
        if now is None or prior is None:
            continue
        if prior == 0:
            ev['line, prior 0: after = n' if now == n else 'line, prior 0: other'] += 1
        elif n == 0:
            ev['line, count 0: gone' if now == 0 else 'line, count 0: other'] += 1
        elif now == n:
            ev['line: set evidence (after = n, prior > 0)'] += 1
        elif now == prior + n:
            ev['line: add evidence (after = prior + n, prior > 0)'] += 1
        else:
            ev['line: other'] += 1
    for p in rec['dropped']:
        if p in view:
            ev['earlier line not written (per id), next view: ' + ('gone' if view[p] == 0 else 'kept')] += 1
        elif p in after:
            ev['earlier line not written (per id), own answer: ' + ('gone (not listed)' if after[p] == 0 else 'kept')] += 1
    seen = [p for p in rec['dropped'] if p in view]
    if seen:
        ev['writes dropping an earlier line, next view: ' + (
            'all gone (replace)' if all(view[p] == 0 for p in seen) else 'some kept')] += 1


def removal_verdict(e):
    """Only removals that can tell the two apart count: units stated and below the prior count. 'subtract' when the
    count after is prior - units on at least MIN_SHARE_VERDICT of them, 'whole line' when the line is gone on that
    share. Omitted units: the default is d when every omitted removal with prior >= 2 dropped by d (a prior of 1
    cannot tell a default of 1 from a whole-line removal)."""
    fit = e.get('removal (units stated), units < prior: after = prior - units', 0)
    whole = e.get('removal (units stated), units < prior: line gone', 0)
    rest = e.get('removal (units stated), units < prior: unchanged', 0) + e.get('removal (units stated), units < prior: other', 0)
    total = fit + whole + rest
    if total < MIN_EVIDENCE:
        v = 'undetermined (too little evidence)'
    elif fit >= MIN_SHARE_VERDICT * total:
        v = 'subtract units, line gone at 0'
    elif whole >= MIN_SHARE_VERDICT * total:
        v = 'removes the whole line'
    else:
        v = 'undetermined (conflicting evidence)'
    if total and total < LOW_EVIDENCE and not v.startswith('undetermined'):
        v += ' (low evidence)'
    drops = collections.Counter()
    for k, n in e.items():
        m = re.fullmatch(r'removal \(units omitted\), prior >= 2: (drop (-?\d+)|line gone)', k)
        if m:
            drops[int(m.group(2)) if m.group(2) else 'line gone'] += n
    if not drops:
        default = 'undetermined (no omitted removal with prior >= 2)'
    elif len(drops) == 1 and isinstance(next(iter(drops)), int):
        d = next(iter(drops))
        default = f'{d} ({drops[d]} removal(s) with prior >= 2' + (', low evidence)' if drops[d] < LOW_EVIDENCE else ')')
    else:
        default = f'undetermined (drops {dict(drops)})'
    consistent = e.get('removal (units stated), units >= prior: line gone', 0)
    return {'verdict': v, 'units_below_prior_after_prior_minus_units': fit, 'units_below_prior_line_gone': whole,
            'units_below_prior_other': rest, 'units_at_or_above_prior_line_gone': consistent,
            'default_units_when_omitted': default}


def verdict(set_ev, add_ev):
    total = set_ev + add_ev
    if total < MIN_EVIDENCE:
        return 'undetermined (too little evidence)', total
    if set_ev >= MIN_SHARE_VERDICT * total:
        return 'set' + (' (low evidence)' if total < LOW_EVIDENCE else ''), total
    if add_ev >= MIN_SHARE_VERDICT * total:
        return 'add' + (' (low evidence)' if total < LOW_EVIDENCE else ''), total
    return 'undetermined (conflicting evidence)', total


# Wesley's published replace verdicts (notes/review-fork3-v6-plan-wesley-2026-12-15/out/*.out)
WESLEY = {
    ('50', 'w-211220fc06', 'stashToCart'): 'replace: 123 dropped-line writes, 0 kept (verified by view)',
    ('50', 'w-9cae654f07', 'set_selection'): 'replace: 42 dropped-line writes, 0 kept (verified by view)',
    ('51', 'w-4b2b46dc39', 'selectionAdd'): 'replace: 89 dropped-line writes, 0 kept (verified by view)',
    ('51', 'w-6000c8c0d8', 'HoldSelection'): 'replace: 9 dropped-line writes, 0 kept (verified by view)',
    ('51', 'w-796213a602', 'setToCart'): 'replace: 87 dropped-line writes, 0 kept (verified by view)',
    ('52', 'w-0a1d70c915', 'HoldToBasket'): 'replace: 25 dropped-line writes, 0 kept (verified by view)',
    ('54', 'w-d79724be2b', 'HoldToBasket'): 'replace: 75 dropped-line writes, 0 kept (verified by view)',
    ('52', 'w-8e8aeb5759', 'hold_item'): 'replace: total = listed lines on 697 dropped-line writes, 54 unreadable, '
                                         '0 kept (supported; no cart view)',
    ('53', 'w-ee5000788d', 'SetToCart'): 'replace: total = listed lines on 466 dropped-line writes, 9 unreadable, '
                                         '0 kept (supported; no cart view)',
}


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                               'tool_semantics.json')
    inv, files, worlds = inventory()
    tools, excluded, views = classify(inv)
    by_world = world_sequences(tools, views)
    cal = calibrate(tools, views, by_world)
    ev = evidence(tools, views, by_world, cal)

    table = []
    for (race, world, tool), spec in sorted(tools.items()):
        st = ev.get((race, world, tool), {})
        c = cal.get((race, world, tool)) or {}
        vs = views.get((race, world), [])
        vc = cal.get((race, world, vs[0]['tool'])) if vs else None
        entry = {
            'race': race, 'world': world, 'tool': tool, 'shape': spec['shape'], 'calls': spec['calls'],
            'args': {k: spec.get(k) for k in ('list_key', 'id_key', 'count_key', 'mode_key')},
            'mode_values': spec['mode_values'],
            'answer': {'forms': dict(st.get('answer_form', {})), 'list_key': c.get('list_key'),
                       'count_key': c.get('count_key'), 'count_key_match_on_first_writes': c.get('count_key_match')},
            'cart_view': ({'tool': vs[0]['tool'], 'list_key': vc and vc.get('list_key'),
                           'count_key': vc and vc.get('count_key'),
                           'count_key_match_on_first_writes': vc and vc.get('count_key_match'),
                           'first_view_before_any_write': cal.get((race, world, '#first_view'))} if vs else None),
            'call_counts': dict(st.get('calls', {})),
            'own_answer_vs_next_view': dict(st.get('own answer vs next view', {})),
            'evidence': {k: dict(v) for k, v in st.items() if k.startswith('mode ') or k == 'whole'},
        }
        if spec['shape'] == 'whole':
            e = st.get('whole', {})
            s = e.get('line: set evidence (after = n, prior > 0)', 0)
            a = e.get('line: add evidence (after = prior + n, prior > 0)', 0)
            line_verdict, total = verdict(s, a)
            kept = sum(v for k, v in e.items() if k.endswith('kept'))
            repeated_bad = e.get('repeated id, conflicting counts (per write): some id not last', 0)
            entry['semantics'] = 'replace' if line_verdict.startswith('set') and not kept else 'undetermined'
            entry['semantics_basis'] = 'Wesley ' + WESLEY.get((race, world, tool), 'n/a')
            entry['line_count_verdict'] = {'verdict': line_verdict, 'set_evidence': s, 'add_evidence': a}
            entry['expectation'] = {
                'cart_after': 'exactly the written lines, each at its written count; lines not written are gone',
                'repeated_id': ('the last count written for the id' if not repeated_bad
                                else 'undetermined (some repeated id did not keep the last count)'),
                'empty_list': ('empties the cart' if e.get('empty list: cart empty after') and not e.get('empty list: other')
                               else 'not observed' if not e.get('empty list: other') else 'undetermined')}
        else:
            per_mode = {}
            for k, e in entry['evidence'].items():
                mode = k.split(' ', 1)[1]
                if mode == 'remove':
                    per_mode[mode] = removal_verdict(e)
                    continue
                s = e.get('set evidence (after = n, prior > 0)', 0)
                a = e.get('add evidence (after = prior + n, prior > 0)', 0)
                cs = e.get('chain (several writes, one view): set evidence (after = last n)', 0)
                ca = e.get('chain (several writes, one view): add evidence (after = start + sum n)', 0)
                v, total = verdict(s + cs, a + ca)
                per_mode[mode] = {'verdict': v, 'verdict_direct_only': verdict(s, a)[0],
                                  'set_evidence_direct': s, 'add_evidence_direct': a,
                                  'set_evidence_chain': cs, 'add_evidence_chain': ca,
                                  'count_0_prior_above_0_line_gone': e.get('count 0, prior > 0: line gone (set evidence)', 0),
                                  'count_0_prior_above_0_unchanged': e.get('count 0, prior > 0: unchanged (add evidence)', 0)}
            entry['per_mode'] = per_mode
            expect = {}
            for m, pm in per_mode.items():
                e = entry['evidence'][f'mode {m}']
                if m == 'remove':
                    rule = {'subtract units, line gone at 0': 'after = max(0, prior - units)',
                            'removes the whole line': 'line gone'}
                    v = pm['verdict'].replace(' (low evidence)', '')
                    expect[m] = {'count_after': rule.get(v, 'undetermined: accept after = max(0, prior - units) or line gone'),
                                 'units_omitted': pm['default_units_when_omitted']}
                    continue
                v = pm['verdict'].replace(' (low evidence)', '')
                rule = {'set': 'after = n', 'add': 'after = prior + n'}
                omitted = collections.Counter({int(k.rsplit(' ', 1)[1]): v2 for k, v2 in e.items()
                                               if k.startswith('count omitted: after - prior = ')})
                expect[m] = {
                    'count_after': rule.get(v, 'undetermined: accept after = n or after = prior + n'),
                    'count_0': ('removes the line' if pm['count_0_prior_above_0_line_gone']
                                and not pm['count_0_prior_above_0_unchanged'] else
                                'not observed' if not pm['count_0_prior_above_0_unchanged'] else 'undetermined'),
                    'count_omitted': (f'adds {next(iter(omitted))} ({sum(omitted.values())} writes)'
                                      if len(omitted) == 1 else 'not observed' if not omitted
                                      else f'undetermined {dict(omitted)}')}
            entry['expectation'] = expect
            entry['semantics'] = '; '.join(
                f"{m}: {per_mode[m]['verdict']}" + (f", omitted units {per_mode[m]['default_units_when_omitted']}"
                                                    if m == 'remove' else '')
                for m in sorted(per_mode, key=lambda m: m == 'remove'))
        table.append(entry)
    ex = [{'race': r, 'world': w, 'tool': t, **v} for (r, w, t), v in sorted(excluded.items())]
    no_write = sorted({f'{r} {w}' for (r, w) in worlds} - {f"{e['race']} {e['world']}" for e in table})
    doc = {'rule': 'README.md, section "The rule"; constants at the top of infer_tool_semantics.py',
           'files_read': dict(files), 'episodes_per_world': {f'{r} {w}': n for (r, w), n in sorted(worlds.items())},
           'worlds_without_cart_write_tool': no_write,
           'cart_write_tools': table, 'excluded_candidates': ex,
           'cart_views': {f'{r} {w}': v for (r, w), v in sorted(views.items())}}
    with open(target, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, indent=1, sort_keys=False)
        fh.write('\n')
    report(doc)


def report(doc):
    p = print
    p('Cart-write tool semantics, races 50-54 (inferred from the race bodies by the rule in README.md)')
    p('files read: ' + ', '.join(f'{k} {v}' for k, v in doc['files_read'].items()))
    p()
    p('Table')
    p(f"{'race':4s} {'world':12s} {'tool':16s} {'shape':6s} {'cart view':16s} {'mode values':36s} semantics")
    for e in doc['cart_write_tools']:
        modes = ', '.join(f"{v}={d['class']}({d['calls']})" for v, d in e['mode_values'].items()) or '-'
        view = e['cart_view']['tool'] if e['cart_view'] else 'none'
        p(f"{e['race']:4s} {e['world']:12s} {e['tool']:16s} {e['shape']:6s} {view:16s} {modes:36s} {e['semantics']}")
    p()
    p('Arguments and answers')
    for e in doc['cart_write_tools']:
        a = e['args']
        keys = (f"list {a['list_key']} / id {a['id_key']} / count {a['count_key']}" if e['shape'] == 'whole'
                else f"id {a['id_key']} / count {a['count_key']} / mode {a['mode_key']}")
        p(f"   race {e['race']} {e['world']} {e['tool']} ({e['calls']} calls): {keys}")
        ans = e['answer']
        p(f"      answer forms: {ans['forms']}")
        if ans['count_key']:
            p(f"      answer lines: list key {ans['list_key']}, count key {ans['count_key']} "
              f"(equals the written count on {ans['count_key_match_on_first_writes']} first writes)")
        v = e['cart_view']
        if v:
            p(f"      cart view {v['tool']}: list key {v['list_key']}, count key {v['count_key']} "
              f"({v['count_key_match_on_first_writes']} first writes); first view before any write "
              f"{v['first_view_before_any_write']}")
        if e['own_answer_vs_next_view']:
            p(f"      count in own answer vs next view: {e['own_answer_vs_next_view']}")
        if e['call_counts']:
            p(f"      calls: {e['call_counts']}")
        p(f"      expectation: {e['expectation']}")
    p()
    p('Evidence (prior = last observed count in the episode; after = own answer, else next cart view before any '
      'other write)')
    for e in doc['cart_write_tools']:
        p(f"   race {e['race']} {e['world']} {e['tool']} [{e['shape']}] -> {e['semantics']}")
        if e['shape'] == 'whole':
            p(f"      basis: {e['semantics_basis']}")
            p(f"      per-line count: {e['line_count_verdict']}")
        for k, ev in e['evidence'].items():
            p(f'      {k}:')
            for kk, vv in sorted(ev.items()):
                p(f'         {kk}: {vv}')
    p()
    p('Checks against published numbers')
    by = {(e['race'], e['tool']): e for e in doc['cart_write_tools']}
    whole = [e for e in doc['cart_write_tools'] if e['shape'] == 'whole']
    p(f"   Wesley: 9 several-line tools replace. Here: {len(whole)} whole tools, verdicts "
      f"{collections.Counter(e['semantics'] for e in whole)}; same tools as Wesley's: "
      f"{sorted((e['race'], e['tool']) for e in whole) == sorted((r, t) for r, _, t in WESLEY)}")
    for e in whole:
        ev = e['evidence']['whole']
        p(f"      race {e['race']} {e['tool']}: writes dropping an earlier line with a view after: all gone "
          f"{ev.get('writes dropping an earlier line, next view: all gone (replace)', 0)}, some kept "
          f"{ev.get('writes dropping an earlier line, next view: some kept', 0)}; Wesley: {WESLEY[(e['race'], e['world'], e['tool'])]}")
    rep = [(r, t, by[(r, t)]['evidence']['whole'].get('repeated id, conflicting counts (per write): every such id after = last', 0))
           for r, t in (('50', 'stashToCart'), ('53', 'SetToCart'))]
    p(f"   Kevin: 1292 conflicting repeated-id writes match the last count (347 stashToCart, 945 SetToCart). Here: "
      + ', '.join(f'{t} {n}' for _, t, n in rep) + f' = {sum(n for *_, n in rep)}')
    rem = by[('53', 'set')]['evidence']['mode remove']
    cells = [('partial', 'stated', 20), ('partial', 'omitted', 12), ('full', 'stated', 1054), ('full', 'omitted', 29)]
    here = {(a, b): rem.get(f"removal (units {b}): " + ('partial, count after > 0' if a == 'partial' else 'full, count after 0'), 0)
            for a, b, _ in cells}
    p('   Kevin: race 53 set removals: ' + '; '.join(
        f"{a} {b}: Kevin {k}, here {here[(a, b)]} ({'match' if here[(a, b)] == k else 'mismatch'})" for a, b, k in cells))
    p()
    p('Excluded candidates (args name a listing id, but not a cart write)')
    for x in doc['excluded_candidates']:
        p(f"   race {x['race']} {x['world']} {x['tool']:16s} calls {x['calls']:6d}, naming an id {x['calls_naming_id']:6d}, "
          f"id with integer {x['calls_with_id_and_integer']:4d}, id with mode word {x['calls_with_id_and_mode_word']:3d}: "
          f"{x['reason']}")
    p()
    p('Worlds without a cart-write tool: ' + (', '.join(doc['worlds_without_cart_write_tool']) or 'none'))
    p('Cart views (no-argument tools whose answers list line objects):')
    for k, vs in doc['cart_views'].items():
        p(f'   {k}: ' + '; '.join(f"{v['tool']} ({v['answers_with_lines']} of {v['calls']} answers list lines)" for v in vs))


if __name__ == '__main__':
    main()
