"""Veto audit on the qualifying replica's real labelled episodes (4,453 episodes of 75 agent versions).

For every real finish (order or decline) of any agent, evaluate each X0 check that can be evaluated from the listing
and the request, and count the correct and wrong finishes it would block. For each block, ask whether the episode's
own observations held another listing that passes the same check and every audited hard veto and that the judge
accepts: a recovery a guaranteed finish could reach.

Inputs are read-only. Output: JSON to argv[1] (default: scratch audit-replica.json)."""
import json
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import replica_data as R  # noqa: E402
import x0checks as X  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/audit-replica.json'
REP = R.Replica()
M34 = X.MODULES['v34']


# ---------------------------------------------------------------------------------------------- the compiled request
def compiled(task):
    """The request as an honest compile states it: the replica's validated reading of the goal text (field, op,
    value), with the one unit the goal writes out. Hidden needs are added only once revealed in the episode."""
    rules = REP.tasks[task]['labels'].get('rules') or {}
    rows = []
    for index, c in enumerate(rules.get('constraints') or []):
        row = {'id': 'c%d' % index, 'item': '1', 'field': c['field'], 'op': c['op'], 'value': c['value'], 'hard': True}
        if task == 't-52bddabbe7' and c['field'] == 'screen_size':
            row['value'], row['unit'] = 43, 'inches'
        rows.append(row)
    needs = [{'id': 'n%d' % index, 'item': '1', 'field': n['field'], 'op': 'eq', 'value': n['value'], 'hard': True}
             for index, n in enumerate(rules.get('needs') or [])]
    s = REP.structure[task]
    return {'rows': rows, 'needs': needs, 'budget': s['budget'], 'cheapest': bool(s['cheapest']), 'aisle': s['aisle'],
            'kind': s['kind'], 'goal': REP.tasks[task]['goal_text']}


def revealed(task, replies, need, upto):
    """A hidden need counts as a stated requirement once the shopper's reply states it in this episode."""
    texts = set()
    for hidden in REP.tasks[task].get('hidden_needs') or []:
        if R_spelled(hidden['field']) == R_spelled(need['field']):
            texts |= set((hidden.get('reveals') or {}).keys()) | ({hidden.get('reveal')} if hidden.get('reveal') else set())
    for step, _, reply in replies:
        if step > upto or not reply:
            continue
        if reply in texts or (R_spelled(need['value']) in R_spelled(reply) and R_spelled(need['field']) in R_spelled(reply)):
            return True
    return False


def R_spelled(text):
    return re.sub(r'[\s_\-]+', ' ', str(text).casefold()).strip()


# ---------------------------------------------------------------------------------------------- per-listing evidence
_ATTR_CACHE = {}


def attr(version, task, pid, row, kind):
    key = (version, task, pid, json.dumps(row, sort_keys=True))
    if key not in _ATTR_CACHE:
        listing = REP.row(pid)
        if version == 'any':
            _ATTR_CACHE[key] = X.attribute_any_value(pid, REP.facts(pid), listing.get('name'), kind, row)
        else:
            _ATTR_CACHE[key] = X.attribute(version, pid, REP.facts(pid), listing.get('name'), kind, row)
    return _ATTR_CACHE[key]


def price(pid):
    value = REP.row(pid).get('price')
    return value if isinstance(value, (int, float)) else None


def listing_evidence(task, pid, spec, *, opened=True, needs=()):
    """Every listing-level check on one listing. ``opened`` False: only the search row is known (no facts)."""
    row = REP.row(pid)
    p = price(pid)
    out = {
        'over_budget': p is not None and p > spec['budget'],
        'out_of_stock': row.get('stock_ok') is False,
        'out_of_category': row.get('aisle_name') != spec['aisle'],
        'member_v33': X.member_v33(row.get('aisle_name'), spec['kind'], spec['goal']),
        'has_detail': REP.facts(pid) is not None,
    }
    for version in ('v33', 'v34', 'any'):
        results = [attr(version, task, pid, r, spec['kind']) if opened else None for r in spec['rows']]
        out['stated_' + version] = results
        out['needs_' + version] = [attr(version, task, pid, r, spec['kind']) if opened else None for r in needs]
    return out


def hard_vetoed(ev, version='any'):
    """The audited hard vetoes on one listing (listing evidence only)."""
    return (ev['over_budget'] or ev['out_of_stock'] or ev['out_of_category']
            or False in ev['stated_' + version] or False in ev['needs_' + version])


def judge(task, pid):
    """The judge's verdict on a one-unit order of ``pid``: the empirical label, an identical twin's label, or the
    replica's validated rule checks; else None (unjudged)."""
    labels = REP.single_labels(task)
    if pid in labels:
        return labels[pid]
    for twin in REP.twins.get(pid, ()):
        if twin in labels:
            return labels[twin]
    rules = REP.tasks[task]['labels'].get('rules') or {}
    if rules.get('validated') and pid in REP.catalogue:
        import importlib
        world = importlib.import_module('r20_replica_world') if 'r20_replica_world' in sys.modules else None
        if world is None:
            sys.path.insert(0, R.REPO + 'tests')
            world = importlib.import_module('r20_replica_world')
        got = world.rule_predict(rules, REP.catalogue[pid], labels, REP.twins, REP.catalogue)
        if got is not None:
            return got[0]
    return None


# ---------------------------------------------------------------------------------------------- search coverage
def coverage(v, upto, spec):
    """R8 as X0 applies it to one item: a chain read to its end, and no discovered in-budget listing left unopened
    (``pending_ids``: an unopened listing has unresolved membership). Returns (complete chain, pending count)."""
    complete = any(R.chain_state(v['chains'], q, upto)[1] for q in v['chains'])
    pending = [pid for pid, step in v['seen'].items() if step <= upto and not (v['opened'].get(pid, 10 ** 6) <= upto)
               and not (price(pid) is not None and price(pid) > spec['budget'])]
    return complete, len(pending)


def declared_order_certificate(v, upto, pid, spec, needs):
    """D22: in a chain the contract declares cheapest-first, every row before ``pid`` is excluded by a hard veto the
    agent had evidence for at the time (row-level: category, budget, stock; opened rows: stated/revealed
    contradiction). Holds when some fetched chain gives that."""
    for q in v['chains']:
        rows, _ = R.chain_state(v['chains'], q, upto)
        if pid not in rows:
            continue
        before = rows[:rows.index(pid)]
        ok = True
        for other in before:
            opened = v['opened'].get(other, 10 ** 6) <= upto
            ev = listing_evidence(v['task'], other, spec, opened=opened, needs=needs)
            if not hard_vetoed(ev):
                ok = False
                break
        if ok:
            return True
    return False


# ---------------------------------------------------------------------------------------------- ranking (D20 rule)
def rank_key(task, pid, v, upto, spec, needs):
    """The rebuild's ranking, fixed before measurement: (1) fewer stated or revealed requirements without positive
    listing evidence; (2) more of those unknown values written in the listing's own name or text; (3) for a declared
    cheapest objective, price ascending; otherwise discovery order; (4) id."""
    opened = v['opened'].get(pid, 10 ** 6) <= upto
    ev = listing_evidence(task, pid, spec, opened=opened, needs=needs)
    results = ev['stated_any'] + ev['needs_any']
    unknown = [r for r, res in zip(spec['rows'] + list(needs), results) if res is not True]
    text = ' '.join(str(REP.row(pid).get(k) or '') for k in ('name', 'about_text')).casefold()
    named = sum(1 for r in unknown if isinstance(r['value'], str) and R_spelled(r['value']) in R_spelled(text))
    p = price(pid) if price(pid) is not None else 10 ** 9
    if __import__('os').environ.get('RANK_PRICE_FIRST') and spec['cheapest']:
        return (p, len(unknown), -named, pid), ev   # comparison variant only: price before evidence
    return (len(unknown), -named, p if spec['cheapest'] else v['seen'].get(pid, 0), p, pid), ev


def decision_rule_pick(v, upto, spec, needs):
    candidates = []
    for pid, step in v['seen'].items():
        if step > upto:
            continue
        key, ev = rank_key(v['task'], pid, v, upto, spec, needs)
        if hard_vetoed(ev):
            continue
        candidates.append((key, pid))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][1]


# ---------------------------------------------------------------------------------------------- the audit
CHECKS = [
    ('quantity', 'Wrong quantity or extra line (single item, quantity one, declared by the goal)'),
    ('over_budget', 'Price above the stated budget (bare listing number read in the request unit)'),
    ('out_of_stock', 'Listing states it is not on the shelf'),
    ('out_of_category', 'Listing category (aisle) is not the requested category (D18, oracle category)'),
    ('d18_x0_nonmember', "v34 category_member says nonmember (X0's own category choice from observed labels)"),
    ('d18_x0_unresolved', 'v34 category rule cannot choose a category: membership stays unresolved (blocks as unknown)'),
    ('member_v33_unresolved', 'v33 membership not provable by code (aisle does not fold to the kind; no request range)'),
    ('stated_contradicted_v33', 'A stated requirement contradicted (v33 compare_requirement False)'),
    ('stated_contradicted_v34', 'A stated requirement contradicted by the listing key and value (v34 D14 False)'),
    ('stated_unknown_v33', 'A stated requirement unknown, none contradicted (v33)'),
    ('stated_unknown_v34', 'A stated requirement unknown, none contradicted (v34 D14)'),
    ('stated_contradicted_any', 'Audited D14: every value the listing gives for a stated property differs (lists and variants included)'),
    ('stated_unknown_any', 'Audited D14: a stated requirement neither stated nor contradicted by any listed value'),
    ('stated_contradicted_variant_only', 'v34 contradicted only because the value sits in a selectable-variant list (v34 False, audited D14 not False)'),
    ('revealed_need_contradicted', 'A revealed hidden need contradicted (audited D14), counted only if revealed before the finish'),
    ('revealed_need_unknown', 'A revealed hidden need unknown, none contradicted (audited D14)'),
    ('r8_no_complete_chain', 'Cheapest goal: no search chain read to its end before the finish (R8 coverage)'),
    ('r8_pending', 'Cheapest goal: discovered in-budget listings left unopened (R8 pending_ids)'),
    ('r8_any', 'Cheapest goal: R8 as a whole (no complete chain, or pending listings)'),
    ('not_cheapest_observed', 'Cheapest goal: an observed listing with no hard veto is cheaper (ranking, not a veto)'),
    ('no_declared_order_certificate', 'Cheapest goal: D22 certificate absent (an earlier row of a cheapest-first chain is not vetoed)'),
]


def main():
    per_check = {name: Counter() for name, _ in CHECKS}
    recover = {name: Counter() for name, _ in CHECKS}
    examples = defaultdict(list)
    decline_rows = []
    rule_rows = []
    nnf = Counter()
    totals = Counter()
    limit = int(__import__('os').environ.get('AUDIT_LIMIT', '0') or 0)
    for episode in (REP.episodes[:limit] if limit else REP.episodes):
        v = R.view(REP, episode)
        task = v['task']
        spec = compiled(task)
        finish = v['finish']
        upto = finish[2] if finish else 10 ** 6
        needs = [n for n in spec['needs'] if revealed(task, v['replies'], n, upto)]
        # ---- the decision rule on this episode's own observations (prediction fixed in rank_key) ----
        pick = decision_rule_pick(v, upto, spec, needs)
        rule_rows.append({'episode': v['episode'], 'task': task, 'agent_correct': v['passed'], 'agent_category': v['category'],
                          'finish': finish[0] if finish else None, 'pick': pick, 'pick_label': judge(task, pick) if pick else None})
        if finish is None:
            continue
        kind, lines, step = finish
        if kind == 'decline':
            complete, pending = coverage(v, upto, spec)
            opened = [pid for pid, s in v['opened'].items() if s <= upto and REP.row(pid).get('aisle_name') == spec['aisle']]
            evs = {pid: listing_evidence(task, pid, spec, opened=True, needs=needs) for pid in opened}
            all_hard = all(hard_vetoed(ev) for ev in evs.values())
            alive = [pid for pid, s in v['seen'].items() if s <= upto and not hard_vetoed(
                listing_evidence(task, pid, spec, opened=v['opened'].get(pid, 10 ** 6) <= upto, needs=needs))]
            decline_rows.append({'episode': v['episode'], 'task': task, 'correct': v['passed'], 'complete_chain': complete,
                                 'pending_in_budget_unopened': pending, 'opened_in_category': len(opened),
                                 'every_opened_in_category_hard_vetoed': all_hard, 'unvetoed_seen': len(alive),
                                 'unvetoed_seen_correct': sum(1 for pid in alive if judge(task, pid) == 'correct')})
            continue
        totals['orders'] += 1
        totals['orders_' + ('correct' if v['passed'] else 'wrong')] += 1
        label = 'correct' if v['passed'] else 'wrong'
        blocked = {}
        single = len(lines) == 1 and lines[0][1] == 1
        blocked['quantity'] = not single
        if not lines:
            continue
        pid = lines[0][0] if len(lines) == 1 else None
        if pid is None:
            for name in per_check:
                if name == 'quantity':
                    per_check[name][label] += 1
            continue
        ev = listing_evidence(task, pid, spec, opened=True, needs=needs)
        blocked['over_budget'] = ev['over_budget']
        blocked['out_of_stock'] = ev['out_of_stock']
        blocked['out_of_category'] = ev['out_of_category']
        rows_seen = [dict(REP.row(p), id=p) for p, s in v['seen'].items() if s <= upto]
        searches = [({'free_search_for': q}, [dict(REP.row(p), id=p) for p in R.chain_state(v['chains'], q, upto)[0]])
                    for q in v['chains']]
        label34 = X.kind_category_v34(spec['kind'], spec['goal'], rows_seen, searches)
        blocked['d18_x0_nonmember'] = label34 is not None and REP.row(pid).get('aisle_name') != label34
        blocked['d18_x0_unresolved'] = label34 is None
        blocked['member_v33_unresolved'] = ev['member_v33'] != 'member'
        has_detail = ev['has_detail']
        for version in ('v33', 'v34', 'any'):
            res = ev['stated_' + version]
            blocked['stated_contradicted_' + version] = has_detail and False in res
            blocked['stated_unknown_' + version] = (not has_detail) or (False not in res and None in res)
        blocked['stated_contradicted_variant_only'] = blocked['stated_contradicted_v34'] and not blocked['stated_contradicted_any']
        nres = ev['needs_any']
        blocked['revealed_need_contradicted'] = has_detail and False in nres
        blocked['revealed_need_unknown'] = bool(needs) and ((not has_detail) or (False not in nres and None in nres))
        if spec['cheapest']:
            complete, pending = coverage(v, upto, spec)
            blocked['r8_no_complete_chain'] = not complete
            blocked['r8_pending'] = pending > 0
            blocked['r8_any'] = (not complete) or pending > 0
            cheaper = [p for p, s in v['seen'].items() if s <= upto and price(p) is not None and price(pid) is not None
                       and price(p) < price(pid) and not hard_vetoed(listing_evidence(task, p, spec, opened=v['opened'].get(p, 10 ** 6) <= upto, needs=needs))]
            blocked['not_cheapest_observed'] = bool(cheaper)
            blocked['no_declared_order_certificate'] = not declared_order_certificate(v, upto, pid, spec, needs)
        # ---- tally, and the recovery question ----
        for name, value in blocked.items():
            if not value:
                continue
            per_check[name][label] += 1
            per_check[name]['cat:' + v['category']] += 1
            if len(examples[name, label]) < 4:
                examples[name, label].append({'episode': v['episode'], 'task': task, 'listing': pid,
                                              'name': REP.row(pid).get('name'), 'aisle': REP.row(pid).get('aisle_name'),
                                              'price': price(pid), 'facts': {k: val for k, val in (REP.facts(pid) or {}).items()
                                                                              if any(w in k for r in spec['rows'] + needs for w in R_spelled(r['field']).split())}})
            # recovery: another observed listing that passes this check and every hard veto, and the judge accepts
            alt = None
            for other, s in sorted(v['seen'].items(), key=lambda kv: kv[1]):
                if s > upto or other == pid:
                    continue
                o_open = v['opened'].get(other, 10 ** 6) <= upto
                o_ev = listing_evidence(task, other, spec, opened=o_open, needs=needs)
                if hard_vetoed(o_ev):
                    continue
                if name.startswith('stated_unknown') and (None in o_ev['stated_' + name.rsplit('_', 1)[1]] or not o_open):
                    continue
                if name == 'member_v33_unresolved' and o_ev['member_v33'] != 'member':
                    continue
                if name.startswith('stated_contradicted') and False in o_ev['stated_' + name.rsplit('_', 1)[1] if name.rsplit('_', 1)[1] in ('v33', 'v34', 'any') else 'stated_any']:
                    continue
                if judge(task, other) == 'correct':
                    alt = 'opened' if o_open else 'seen'
                    break
            recover[name][label + ':' + (alt or 'none')] += 1
        if v['category'] == 'needs_not_found':
            nnf['revealed' if needs else 'not_revealed'] += 1
            if needs and has_detail and False in nres:
                nnf['revealed_and_contradicted'] += 1
    # ---- the decision rule's pick on every episode's observations ----
    rule = Counter()
    for row in rule_rows:
        agent = 'agent_correct' if row['agent_correct'] else ('agent_' + (row['finish'] or 'no_finish') + '_wrong')
        pick = 'none' if row['pick'] is None else (row['pick_label'] or 'unjudged')
        rule[agent + '|' + pick] += 1
    result = {
        'totals': dict(totals), 'checks': {name: {'description': desc, 'blocked': dict(per_check[name]),
                                                  'recovery': dict(recover[name])} for name, desc in CHECKS},
        'examples': {f'{name}|{label}': rows for (name, label), rows in examples.items()},
        'declines': decline_rows, 'needs_not_found_orders': dict(nnf), 'decision_rule': dict(rule),
        'decision_rule_rows': rule_rows,
    }
    with open(OUT, 'w') as handle:
        json.dump(result, handle, indent=1, default=str)
    for name, desc in CHECKS:
        c = per_check[name]
        print(f"{name:32} correct {c['correct']:5}  wrong {c['wrong']:5}  recov {dict(recover[name])}")
    print(totals)


if __name__ == '__main__':
    main()
