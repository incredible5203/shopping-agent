"""Read-only contrasts from the logged replica. Run with python3 -IB SCRIPT PAID_ROOT.

No agent, grader or client is loaded. --fixture-v25 ROOT treats PAID_ROOT as a v26
recording and pairs it with v25 for testing the reader on unrelated recordings.
"""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TASK = re.compile(r't-[a-f0-9]{10}(?:\+t-[a-f0-9]{10})*')
TOOLS = ('find_goods', 'detail_product', 'contrast_products', 'contact_customer',
         'put_quantity', 'trolley_contents', 'submit_purchase', 'decline')
TOPICS = dict(
    size=r'\b(?:size|sizing|width|height|length|dimensions?|capacity|fit)\b',
    color=r'\bcolou?rs?\b', material=r'\b(?:material|fabric|composition)\b',
    price=r'\b(?:budget|cost|price|spend|cheapest)\b',
    total=r'\b(?:total|subtotal|bill|amount due)\b',
    quantity=r'\b(?:how many|quantity|quantities|units?|count)\b',
    stock=r'\b(?:stock|available|availability|sold out)\b',
)
AUTH = re.compile(r'\b(?:approv\w*|consent|permission|authori[zs]\w*|go ahead|shall i|may i|'
                  r'can i|should i|ok(?:ay)?|confirm\w*)\b', re.I)
OBJECT = re.compile(r'\b(?:buy|order|place|check ?out|purchase|basket|cart|proceed)\b', re.I)
REPLY_KINDS = ('recorded', 'generic', 'pacing', 'hidden_need', 'subject_decoy', 'confused')
HOLD = {'required step pending':'duty_pending', 'order not verified':'unverified_order',
        'message unavailable':'message_unavailable', 'choice pending':'choice_pending',
        'choice incomplete or cancelled':'choice_or_cancel'}
TRACES = ('forced_buy_held', 'gate_unproven', 'cart_refused', 'hr_sold_swap', 'hr_notice_again',
          'forced_refuse', 'fit_hold', 'line_hold', 'crash', 'soft_crash', 'hr_sold_swap_none',
          'hr_sold_swap_refused', 'hr_notice_gate', 'hr_notice_skip', 'qty_fixed', 'hr_hear_again',
          'change_cap', 'changed_hunt', 'price_is_budget', 'decline_held', 'decline_filled',
          'total_told', 'he_drop_map', 'short_cart_refused', 'refuse_blocked')


def read(path):
    return json.loads(path.read_bytes())


def constant(path, name):
    """Read static definitions without running code from the harness."""
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(name)


CELLS = constant(HERE/'run.py', 'CELLS')
PINS = constant(HERE/'run.py', 'PINS')
TEXTS = constant(ROOT/'tests/r20_replica_world.py', 'CHECKOUT_TEXTS')
EVENTS = [(ground.replace(' ', '_'), re.compile(re.escape(text)
           .replace(re.escape('{amount}'), r'\d+').replace(re.escape('{prop}'), '.+')))
          for ground, texts in TEXTS.items() for text in texts]


def refusal_type(refusal):
    labels = {ground for text in refusal if isinstance(text, str)
              for ground, pattern in EVENTS if pattern.fullmatch(text)}
    return next(iter(labels)) if len(labels) == 1 else 'unclassified'


def permission(text):
    return bool(AUTH.search(text) and OBJECT.search(text))


def tool(call):
    name = call.get('name')
    return name if name in TOOLS else 'other_tool'


def flow(world):
    calls, seen = world['canonical_calls'], world['canonical_observations']
    if len(calls) != len(seen):
        raise ValueError('Canonical observations do not align with actions')
    return list(zip(calls, seen))


def first_change(a, b):
    for i, ((c, x), (d, y)) in enumerate(zip(a, b), 1):
        field = ('tool' if c.get('name') != d.get('name') else
                 'arguments' if c.get('args') != d.get('args') else
                 'observation' if x != y else None)
        if field:
            return [i, field, tool(c), tool(d)]
    if len(a) != len(b):
        i = min(len(a), len(b))
        return [i+1, 'length', tool(a[i][0]) if i < len(a) else 'end',
                tool(b[i][0]) if i < len(b) else 'end']
    return None


def receipt(lines, row):
    """Update from the store's acknowledged quantity, ignoring unconfirmed edits."""
    if not isinstance(row, dict) or not isinstance(row.get('id'), str) or type(row.get('qty')) is not int:
        return False
    if row['qty'] > 0:
        lines[row['id']] = row['qty']
    else:
        lines.pop(row['id'], None)
    return True


def cart_change(a, b):
    if a.keys() != b.keys():
        return 'items_changed'
    return 'same' if a == b else 'units_changed'


def compare_orders(worlds):
    if not all(w['orders'] for w in worlds):
        return 'not_both_ordered'
    return cart_change(*({r['id']:r['how_many'] for r in w['orders'][-1]['lines']} for w in worlds))


def observe(world, trace, steps):
    counts, cart = Counter(), {}
    refused = None
    outcome = 'ordered' if world['orders'] else 'declined' if world['declines'] else 'other'
    counts[outcome] = 1
    counts['shop_actions'] = len(world['calls'])
    counts['canonical_actions'] = len(steps)
    counts['messages'] = len(world['messages'])
    counts['refused_messages'] = len(world['refused_messages'])
    for message in world['messages']:
        if permission(message):
            counts['permission_wording'] += 1
        for label, pattern in TOPICS.items():
            if re.search(pattern, message, re.I):
                counts['topic_'+label] += 1
    for reply in world['replies']:
        if isinstance(reply, str):
            for label, pattern in TOPICS.items():
                if re.search(pattern, reply, re.I):
                    counts['reply_mentions_'+label] += 1
    for row in world.get('shopper_log', []):
        kind = row.get('kind')
        counts['reply_'+(kind if kind in REPLY_KINDS else 'other')] += 1
    for call, obs in steps:
        name = tool(call)
        counts[name] += 1
        obj = obs if isinstance(obs, dict) else {}
        if name == 'put_quantity':
            before = cart.copy()
            if receipt(cart, obj):
                counts['cart_ack'] += 1
                counts['decreased_line'] += int(any(cart.get(k, 0) < n for k,n in before.items()))
                if refused is not None:
                    counts['edits_after_refusal'] += int(cart != before)
            else:
                counts['unconfirmed_edit'] += 1
        if name == 'trolley_contents' and isinstance(obj.get('lines_lines'), list):
            snapshot = {}
            if all(receipt(snapshot, r) for r in obj['lines_lines']):
                cart = snapshot
        if name == 'submit_purchase':
            if refused is not None:
                counts['retry'] += 1
                change = cart_change(refused, cart)
                counts['retry_'+change] += 1
            if obj.get('refusal'):
                counts['checkout_refusal'] += 1
                ground = refusal_type(obj['refusal'])
                counts['event_'+ground] += 1
                if ground == 'drop' and any(re.search(TOPICS['size'], t, re.I) for t in obj['refusal'] if isinstance(t, str)):
                    counts['drop_mentions_size'] += 1
                refused = cart.copy()
        if refused is not None and name == 'contact_customer':
            counts['contacts_after_refusal'] += 1
    if refused is not None:
        counts['after_refusal_'+outcome] += 1
    for row in trace:
        if not isinstance(row, dict):
            continue
        kind = row.get('kind')
        if kind in TRACES:
            counts[kind] += 1
        if kind == 'blocked':
            counts[HOLD.get(row.get('reason'), 'other_block')] += 1
        if kind == 'gate' and row.get('stage') == 'order':
            counts['order_gate'] += 1
        if kind == 'brief' and isinstance(row.get('brief'), dict):
            duties = row['brief'].get('process') or []
            if any(isinstance(d, dict) and permission(str(d.get('step',''))) for d in duties):
                counts['permission_in_brief'] += 1
        if kind == 'end':
            counts['overrun'] += int(bool(row.get('overrun')))
            for k in ('skips', 'cuts'):
                if type(row.get(k)) is int:
                    counts['model_'+k] += row[k]
        if kind == 'calls' and isinstance(row.get('model'), list):
            for r in row['model']:
                purpose = str(r.get('call', '')).split('.')[0] if isinstance(r, dict) else ''
                if purpose in ('gate','loop','hear','note'):
                    counts['model_'+purpose] += 1
    if outcome != 'ordered' and (counts['permission_wording'] or counts['permission_in_brief']):
        if any(counts[k] for k in ('forced_buy_held', 'gate_unproven', 'duty_pending', 'unverified_order')):
            counts['hold_with_permission_signal'] = 1
    return +counts


def cell_data(base, cell, version, fixture):
    folder = base/f'{cell}-{version}-s0'
    plan = read(folder/'plan.json')
    if not fixture and plan['artifacts']['X0'][1] != PINS[version]:
        raise ValueError('Unexpected artifact')
    rows = [json.loads(line) for line in (folder/'episodes.jsonl').read_text().splitlines()]
    tasks = [t for slot,t in plan['jobs'] if slot == 'X0' and TASK.fullmatch(t)]
    size, n = CELLS[cell][:2]
    if (plan['dry'] or len(rows) != n or len(tasks) != n or len(set(tasks)) != n
            or sorted(r['task'] for r in rows) != sorted(tasks)
            or any(len(t.split('+')) != size for t in tasks)):
        raise ValueError('Incomplete assignments in '+cell+' '+version)
    return folder, tasks


def analyse(roots, fixture):
    versions = list(roots)
    all_totals = {v:Counter() for v in roots}
    by_event = {v:{} for v in roots}
    cells, cases = {}, []
    for cell in CELLS:
        sources = {v:cell_data(root, cell, v, fixture) for v,root in roots.items()}
        tasks = sources[versions[0]][1]
        if tasks != sources[versions[1]][1]:
            raise ValueError('Assignments differ for '+cell)
        totals = {v:Counter() for v in roots}
        shifts, firsts, orders = Counter(), Counter(), Counter()
        for task in tasks:
            worlds, steps, metrics = [], [], []
            for v,(folder,_) in sources.items():
                filename = 'X0-'+task+'.json'
                world = read(folder/'worlds'/filename)
                if world['task'] != task:
                    raise ValueError('World task mismatch')
                worlds.append(world)
                steps.append(flow(world))
                counts = observe(world, read(folder/'events'/filename), steps[-1])
                totals[v].update(counts)
                all_totals[v].update(counts)
                metrics.append(counts)
            for k in ('variants','contract_style','max_steps','message_limit','page_size'):
                if worlds[0][k] != worlds[1][k]:
                    raise ValueError('World configuration mismatch for '+k)
            first = first_change(*steps)
            firsts[first[1] if first else 'identical'] += 1
            left, right = metrics
            ending = [next(k for k in ('ordered','declined','other') if m[k]) for m in metrics]
            shifts[' -> '.join(ending)] += 1
            order = compare_orders(worlds)
            orders[order] += 1
            event = [next((k[6:] for k in m if k.startswith('event_')), None) for m in metrics]
            for v, ground, terminal, m in zip(versions, event, ending, metrics):
                if ground:
                    summary = by_event[v].setdefault(ground, Counter())
                    summary['episodes'] += 1
                    summary[terminal] += 1
                    if not m['retry']:
                        summary['no_retry'] += 1
                    for key in ('retry_same','retry_items_changed','retry_units_changed',
                                'contacts_after_refusal','edits_after_refusal'):
                        summary[key] += m[key]
            diff = {k:[left[k], right[k]] for k in sorted(left.keys()|right.keys()) if left[k] != right[k]}
            cases.append(dict(cell=cell,task=task,first=first,ending=ending,order=order,event=event,changes=diff))
        cells[cell] = dict(totals=totals, terminal_pairs=shifts, first_changes=firsts, order_comparisons=orders)
    return dict(versions=versions, fixture=fixture, pairs=len(cases), totals=all_totals, cells=cells,
                by_event=by_event,
                scope=[
                    'Descriptive only. Pair order follows versions. No grader, client or agent execution.',
                    'First difference is [one-based canonical action, field, left tool, right tool]. No model replay.',
                    'Changes show unequal counts only. Requests, topics, result labels and events count occurrences.',
                    'Topics in outbound messages and mentions in replies are nonexclusive lexical indicators. A hold with a permission signal records episode-level co-occurrence only.',
                    'Trace coverage differs by version. For example, gate_unproven is v0-specific and overrun, skips and cuts are recorded by v2.',
                    'Events match recorded checkout refusals to replica templates. In checkout_events cells the first refusal is forced.',
                    'Retry and final order comparisons use observed IDs and units only. Units_changed means the same IDs with different counts. Prices, options and correctness are separate questions.',
                    'A submitted checkout is an attempt. Ordered and declined use recorded terminal actions. An average across cells does not estimate a race score.',
                ], cases=cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paid', type=Path)
    parser.add_argument('--fixture-v25', type=Path)
    args = parser.parse_args()
    roots = {'v25':args.fixture_v25, 'v26':args.paid} if args.fixture_v25 else {'v0':args.paid, 'v2':args.paid}
    print(json.dumps(analyse(roots, bool(args.fixture_v25)), indent=2, sort_keys=True))
