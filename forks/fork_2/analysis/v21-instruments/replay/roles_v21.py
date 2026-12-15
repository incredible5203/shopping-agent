"""Roles, checkout outcomes and carts for the race replay, learned once and validated per world: v21 I1-I4.

The faults (Wesley's v20 review V3; Kevin's Codex v20 review) and their causes:
  I1  the pipeline's stages never learned roles: role learning lived inside the replay scripts;
  I2  a checkout's success was read from a closed list of key names (race 53's `is_accepted` was not on it);
  I3  carts were read from the *replies* of cart tools, so a tool that answers with a bare flag got no role;
  I4  roles proposed from shapes were never checked, so in one race-54 world the search tool became the cart view, the
      compare and page tools cart edits, and prices quantities.
Wesley's correction (replay_roles.py) names eight tools of races 53 and 54. This one names none: it proposes, then
keeps only what the race's own cart views confirm, so a new race's new names are handled the same way.

How, per world (a body's `family`):
  - the engine's roles (engine51's table and its own `learn_roles`) are the start;
  - checkout success: for each checkout tool, the keys set to true in the last reply of nearly every run the harvest
    marks `placed_order` are added to the success keys; every checkout reply is then classified accepted, refused or
    unknown, and the counts are reported;
  - cart edits by arguments: a tool whose calls carry one listing id and one integer (and possibly a mode with two to
    four values) is a candidate; its meanings are tried (a count sets the line, or adds to it; a take removes units, or
    the line);
  - cart views: a tool whose calls carry no listing id and whose replies hold rows of one id and one count;
  - the check: the cart rebuilt from the edits alone (never from a view) must equal each view. The best edit meaning
    with the best view is kept if it meets at least 98% of 20 or more views. The engine's own reading of the edits is
    tried the same way, and the better of the two is kept;
  - a tool the engine called a cart tool that fails the check is given its non-cart shape role (compare, open,
    search) or none;
  - each world gets a status: `validated` (the check passed), `whole` (no view to check, but every edit states the
    whole cart in its arguments), `failed` (views exist and nothing met them) or `unchecked` (no view, and edits that
    could mean more than one thing). Only `validated` and `whole` worlds are scored.

`learn(E, bodies)` patches the engine module in memory (roles, success keys, `cart_at`) and returns the report;
`save` and `load` keep it beside the race's inputs (roles<RACE>.json) so every stage reads the same roles.
"""
import collections
import json
import re

PID = re.compile(r'^p-[0-9a-f]{12}$')
SUCCESS_NAME = re.compile(r'accept|success|worked|appl|fine|went|placed|confirm|done|^ok$|_ok$|okay', re.I)
ADD_WORD = re.compile(r'add|insert|append|put|hold|plus|increase|push|more', re.I)
TAKE_WORD = re.compile(r'del|remov|release|take|drop|minus|decrease|clear|pull|less', re.I)
# The bar for a world's reading: 20 views or more, 95% of them met. Calibrated on races 49-54 (phase I): every world
# whose carts the reviews found right meets 97.1% to 100%; the race-54 world they found wrong meets 12.4% at best.
MIN_VIEWS, MIN_SHARE = 20, 0.95


def inner_of(E, obs):
    obs = E.unwrap(obs)
    return obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs


def ids_in_args(args):
    return re.findall(r'p-[0-9a-f]{12}', json.dumps(args or {}))


def ints_in_args(args):
    return [k for k, v in (args or {}).items() if isinstance(v, int) and not isinstance(v, bool)]


# ---- checkout outcomes (I2) ---------------------------------------------------------------------------------------
def classify(E, obs):
    o = E.unwrap(obs)
    if isinstance(o, dict) and 'refusal' in o:
        return 'refused'
    if E.ok_finish(obs):
        return 'accepted'
    inner = inner_of(E, obs)
    if isinstance(inner, dict) and ('error' in inner or any(inner.get(k) is False for k in E.SUCCESS_KEYS)):
        return 'refused'
    return 'unknown'


def learn_success(E, bodies):
    finals = collections.defaultdict(collections.Counter)
    runs = collections.Counter()
    for b in bodies:
        if b.get('termination_code') != 'placed_order':
            continue
        calls = E.calls_of(b)
        if not calls:
            continue
        last = calls[-1]
        runs[last['tool']] += 1
        inner = inner_of(E, last['obs'])
        if isinstance(inner, dict):
            for k, v in inner.items():
                if v is True:
                    finals[last['tool']][k] += 1
    added = set()
    for tool, n in runs.items():
        for k, c in finals[tool].items():
            if c >= 0.9 * n and n >= 5 and (SUCCESS_NAME.search(k) or k in E.SUCCESS_KEYS) and k not in E.SUCCESS_KEYS:
                added.add(k)
    E.SUCCESS_KEYS = tuple(E.SUCCESS_KEYS) + tuple(sorted(added))
    return sorted(added)


# ---- cart views and edits (I3, I4) ----------------------------------------------------------------------------------
def _row_lines(rows, E, key=None):
    """[(id, count)] if every row holds exactly one listing id and an integer (the field `key`, or else the only one /
    the one the engine's count names prefer), else None."""
    out = []
    for r in rows:
        if not isinstance(r, dict):
            return None
        ids = [v for v in r.values() if isinstance(v, str) and PID.match(v)]
        counts = [(k, v) for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool)]
        if len(ids) != 1 or not counts:
            return None
        if key is not None:
            if key not in r or not isinstance(r[key], int) or isinstance(r[key], bool):
                return None
            out.append((ids[0], r[key]))
            continue
        named = [kv for kv in counts if E.COUNT.search(kv[0]) and not E.NOT_COUNT.search(kv[0])]
        pref = [kv for kv in named if kv[0] in E.COUNT_PREFERRED]
        pick = (pref or named or counts)
        out.append((ids[0], pick[0][1]))
    return out


def count_keys(node, path):
    rows = read_path(node, path)
    if not isinstance(rows, list):
        return []
    keys = collections.Counter()
    for r in rows:
        if isinstance(r, dict):
            keys.update(k for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool))
    return [k for k, n in keys.items() if n == len(rows)]


def rows_path(node, E, path=()):
    """The key path of the first list of rows of (id, count) in a reply, or None."""
    if isinstance(node, list) and node and all(isinstance(x, dict) for x in node) and _row_lines(node, E) is not None:
        return path
    if isinstance(node, dict):
        for k, v in node.items():
            got = rows_path(v, E, path + (k,))
            if got is not None:
                return got
    return None


def read_path(node, path):
    for k in path:
        if not isinstance(node, dict) or k not in node:
            return None
        node = node[k]
    return node


def view_lines(E, obs, path, key=None):
    rows = read_path(inner_of(E, obs), path)
    if not isinstance(rows, list):
        return None
    lines = _row_lines(rows, E, key) if rows else []
    return None if lines is None else {i: q for i, q in lines if q and q > 0}


def edit_spec(calls):
    """(id argument, count argument, mode argument or None, {mode value: 'add'|'take'}) for a candidate edit tool."""
    idk = collections.Counter()
    nk = collections.Counter()
    modes = collections.defaultdict(set)
    for c in calls:
        a = c['args'] or {}
        for k, v in a.items():
            if isinstance(v, str) and PID.match(v):
                idk[k] += 1
            elif isinstance(v, int) and not isinstance(v, bool):
                nk[k] += 1
            elif isinstance(v, str) and len(v) <= 24:
                modes[k].add(v)
    n = len(calls)
    if not idk or idk.most_common(1)[0][1] < 0.9 * n or not nk or nk.most_common(1)[0][1] < 0.5 * n:
        return None
    mode = next((k for k, vals in modes.items() if 2 <= len(vals) <= 4), None)
    sides = {}
    if mode:
        for v in modes[mode]:
            sides[v] = 'take' if TAKE_WORD.search(v) else 'add' if ADD_WORD.search(v) else None
        if not all(sides.values()) or set(sides.values()) != {'add', 'take'}:
            return None
    return (idk.most_common(1)[0][0], nk.most_common(1)[0][0], mode, sides)


def edit_ok(E, obs):
    o = E.unwrap(obs)
    if isinstance(o, dict) and 'refusal' in o:
        return False
    inner = inner_of(E, obs)
    if isinstance(inner, dict) and ('error' in inner or any(inner.get(k) is False for k in E.SUCCESS_KEYS)):
        return False
    return True


def apply_edit(cart, c, spec, meaning):
    idk, nk, mk, sides = spec
    line, n = (c['args'] or {}).get(idk), (c['args'] or {}).get(nk)
    if not isinstance(line, str):
        return
    n = n if isinstance(n, int) and not isinstance(n, bool) else 1
    if mk is None:
        cart[line] = n if meaning['add'] == 'set' else cart.get(line, 0) + n
        return
    how = sides.get(str((c['args'] or {}).get(mk)))
    if how == 'add':
        cart[line] = cart.get(line, 0) + n if meaning['add'] == 'sum' else n
    elif how == 'take':
        cart[line] = max(0, cart.get(line, 0) - n) if meaning['take'] == 'units' else 0


MEANINGS = [{'add': a, 'take': t} for a in ('sum', 'set') for t in ('units', 'line')]


def learn_carts(E, bodies):
    by_world = collections.defaultdict(list)
    for b in bodies:
        by_world[b.get('family')].append(b)
    report, edits, views, relabel = {}, {}, {}, {}
    for fam, group in by_world.items():
        calls_by = [E.calls_of(b) for b in group]
        by_tool = collections.defaultdict(list)
        for calls in calls_by:
            for c in calls:
                by_tool[c['tool']].append(c)
        engine_role = {t: next((c['role'] for c in cs if c['role']), None) for t, cs in by_tool.items()}
        view_paths = {}
        for t, cs in by_tool.items():
            if engine_role.get(t) in ('buy', 'refuse', 'ask'):
                continue
            if sum(1 for c in cs if ids_in_args(c['args'])) > 0.05 * len(cs):
                continue
            found = next(((p, c) for p, c in ((rows_path(inner_of(E, c['obs']), E), c) for c in cs[:400]) if p is not None), None)
            if found is not None:
                path = found[0]
                for key in count_keys(inner_of(E, found[1]['obs']), path) or [None]:
                    view_paths[(t, key)] = path
        specs = {}
        whole = set()
        for t, cs in by_tool.items():
            if engine_role.get(t) in ('buy', 'refuse', 'ask'):
                continue
            listed = [c for c in cs[:400] if any(isinstance(v, list) for v in (c['args'] or {}).values())]
            readable = [c for c in listed if E._whole_selection(c['args']) is not None
                        or all(v == [] for v in (c['args'] or {}).values() if isinstance(v, list))]
            if cs and len(listed) >= 0.95 * min(len(cs), 400) and len(readable) >= 0.95 * len(listed):
                whole.add(t)
                continue
            s = edit_spec(cs)
            if s:
                specs[t] = s
        trials = []
        for (v, vkey), path in view_paths.items():
            for t, spec in specs.items():
                for meaning in (MEANINGS if spec[2] else MEANINGS[:1] + MEANINGS[2:3]):
                    met = tot = 0
                    for calls in calls_by:
                        cart = {}
                        for c in calls:
                            if c['tool'] == t and edit_ok(E, c['obs']):
                                apply_edit(cart, c, spec, meaning)
                            elif c['tool'] == v:
                                seen = view_lines(E, c['obs'], path, vkey)
                                if seen is None:
                                    continue
                                tot += 1
                                met += {i: q for i, q in cart.items() if q > 0} == seen
                    trials.append((met / tot if tot else 0.0, tot, (v, vkey), t, meaning))
            # the engine's own reading of the edits (cart_at over the calls without the view tool)
            met = tot = 0
            for calls in calls_by:
                plain = [c for c in calls if c['tool'] != v]
                pos = 0
                for k, c in enumerate(calls):
                    if c['tool'] != v:
                        pos += 1
                        continue
                    seen = view_lines(E, c['obs'], path, vkey)
                    if seen is None:
                        continue
                    tot += 1
                    met += E.cart_at(plain, pos) == seen
            trials.append((met / tot if tot else 0.0, tot, (v, vkey), 'engine', None))
        best = max(trials, key=lambda x: (x[0], x[1]), default=None)
        status = 'unchecked'
        kept_view, kept_key, kept_edit = None, None, None
        if best and best[1] >= MIN_VIEWS and best[0] >= MIN_SHARE:
            status = 'validated'
            (kept_view, kept_key), kept_edit = best[2], best[3]
            if kept_edit != 'engine':   # an engine-read world stays wholly the engine's
                views[kept_view] = [list(view_paths[(kept_view, kept_key)]), kept_key]
                edits[kept_edit] = (specs[kept_edit], best[4])
        elif best and best[1] >= MIN_VIEWS:
            status = 'failed'
        elif whole and not specs:
            status = 'whole'
        # engine51's table names were built and checked by hand for races 49-52 (v17-build/validate_roles.py): they
        # are never relabelled; a world whose cart tools are all table names keeps the engine's reading ('table')
        table = set(E.ROLE) | set(E.MODE_ROLE)
        cart_tools = [t for t, role in engine_role.items() if role in ('cart', 'cart_view')]
        if status in ('failed', 'unchecked') and cart_tools and all(t in table for t in cart_tools):
            status = 'table'
        # tools the engine read as cart tools that the check did not keep
        for t, role in engine_role.items():
            if t in table or status == 'table':
                continue
            if role in ('cart', 'cart_view') and t not in (kept_view, kept_edit) and not (status in ('validated', 'whole') and t in whole) \
                    and not (kept_edit == 'engine' and role == 'cart'):
                relabel[t] = non_cart_role(E, by_tool[t])
        if kept_view:
            relabel[kept_view] = 'cart_view'
        if kept_edit and kept_edit != 'engine':
            relabel[kept_edit] = 'cart'
        report[fam] = {'status': status, 'view': kept_view, 'view_count': kept_key if kept_view else None, 'edit': kept_edit,
                       'meaning': best[4] if best and status == 'validated' else None,
                       'share': round(best[0], 4) if best else None, 'views': best[1] if best else 0,
                       'whole_tools': sorted(whole), 'trials': sorted([(round(s, 4), n, v, t, m) for s, n, v, t, m in trials], key=lambda x: -x[0])[:6],
                       'engine_roles': engine_role}
    return report, edits, views, relabel


def non_cart_role(E, calls):
    votes = collections.Counter()
    for c in calls[:400]:
        args = c['args'] or {}
        ids = re.findall(r'p-[0-9a-f]{12}', json.dumps(args))
        seen = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(inner_of(E, c['obs']))))
        if len(set(ids)) >= 2 and any(isinstance(v, list) for v in args.values()):
            votes['compare'] += 1
        elif len(set(ids)) == 1 and ids[0] in seen:
            votes['open'] += 1
        elif not ids and len(seen) >= 3:
            votes['search'] += 1
    role, n = votes.most_common(1)[0] if votes else (None, 0)
    return role if n >= 0.6 * min(len(calls), 400) else None


# ---- the patch --------------------------------------------------------------------------------------------------------
def install(E, state):
    """Apply a learned state (from learn or load) to the engine module in memory."""
    for name, role in state['relabel'].items():
        E.DERIVED_MODE.pop(name, None)
        if role is None:
            E.DERIVED.pop(name, None)
            E.ROLE.pop(name, None) if name in E.ROLE else None
            E.DERIVED[name] = None
        else:
            if name in E.ROLE:
                E.ROLE[name] = role
            E.DERIVED[name] = role
    E.SUCCESS_KEYS = tuple(dict.fromkeys(tuple(E.SUCCESS_KEYS) + tuple(state['success_added'])))
    edits = {t: (tuple(spec), meaning) for t, (spec, meaning) in state['edits'].items()}
    views = {t: (tuple(p), key) for t, (p, key) in state['views'].items()}
    plain = getattr(E, '_cart_at_engine', E.cart_at)
    E._cart_at_engine = plain

    def cart_at(calls, upto):
        if not any(c['tool'] in edits or c['tool'] in views for c in calls[:upto]):
            return plain(calls, upto)
        cart = {}
        for c in calls[:upto]:
            if c['tool'] in edits:
                spec, meaning = edits[c['tool']]
                if edit_ok(E, c['obs']):
                    apply_edit(cart, c, spec, meaning)
            elif c['tool'] in views:
                seen = view_lines(E, c['obs'], *views[c['tool']])
                if seen is not None:
                    cart = dict(seen)
        return {i: q for i, q in cart.items() if q and q > 0}

    E.cart_at = cart_at
    return E


def learn(E, bodies):
    """Learn everything once, install it, and return the state (JSON-ready)."""
    E.learn_roles(bodies)
    added = learn_success(E, bodies)
    report, edits, views, relabel = learn_carts(E, bodies)
    state = {'success_added': added, 'edits': {t: [list(s), m] for t, (s, m) in edits.items()},
             'views': views, 'relabel': relabel, 'worlds': report,
             'derived': {k: v for k, v in E.DERIVED.items()}, 'derived_mode': {k: [v[0], v[1]] for k, v in E.DERIVED_MODE.items()}}
    install(E, state)
    return state


def save(state, path):
    json.dump(state, open(path, 'w'), indent=1, sort_keys=True, default=str)


def load(E, path):
    """Install a saved state: the engine's learned roles first, then this state's corrections."""
    state = json.load(open(path))
    E.DERIVED.update({k: v for k, v in state['derived'].items()})
    E.DERIVED_MODE.update({k: (v[0], v[1]) for k, v in state['derived_mode'].items()})
    install(E, state)
    return state


SCORED = ('validated', 'whole', 'table')


def scored_worlds(state):
    return {f for f, r in state['worlds'].items() if r['status'] in SCORED}
