"""Shared loader for the race-52 paired review (scratch, read-only on the harvest).

The cart rebuild is the adapted field_divergence.load logic (frozen code + departures D1-D3, see ../out/departures.diff).
Extra fields: family, validator, termination, end_reason, messages, cart with quantities, ids seen in any observation,
ids seen in search results, steps, refusal events. Heard / held-back follow field_divergence.py (shopper_replies classes,
held back = heard in >= 2 runs of the task in the field). Shape = most common line count of the field's passing orders
(fallback: placed orders).
"""
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapted'))
import field_divergence as FD  # noqa: E402
import race_order_probe as O  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
SEARCH = re.compile(r'query|seek|hunt|search|find|sift|narrow|screen|shelf|explore', re.I)
MSG_TOOLS = re.compile(r'say|ask|message|user|buyer', re.I)


def nested_true(obs):
    return isinstance(obs, dict) and (any(v is True for v in obs.values()) or
                                      any(isinstance(v, dict) and any(x is True for x in v.values()) for v in obs.values()))


def has_notes(obs):
    """An injected event: a 'refusal' key, or the tool result nested one level beside a list of notes."""
    if not isinstance(obs, dict):
        return False
    if 'refusal' in obs:
        return True
    return len(obs) == 2 and any(isinstance(v, dict) for v in obs.values()) and any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in obs.values())


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                fam = body.get('family') or item.get('family')
                cart, pairs, seen, seen_search, opened, carted = {}, [], set(), set(), set(), set()
                events, first_event_step, step_i = 0, None, 0
                tools = collections.Counter()
                for step in body.get('interaction') or []:
                    step_i += 1
                    for call in step.get('calls') or []:
                        name, obs, args = str(call.get('tool_name')), call.get('observation'), call.get('args') or {}
                        tools[name] += 1
                        ids = set(PID.findall(json.dumps(obs)))
                        seen |= ids
                        if SEARCH.search(name):
                            seen_search |= ids
                        if has_notes(obs):
                            events += 1
                            if first_event_step is None:
                                first_event_step = step_i
                        arg_ids = set(PID.findall(json.dumps(args)))
                        lines = O.M.cart_lines(obs, fam) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart = {i: q for i, q in lines}
                            carted |= {i for i, q in lines if q > 0}
                            continue
                        rows = O.whole_selection(args)
                        if rows is not None and nested_true(obs):
                            cart = {i: q for i, q in rows}
                            carted |= {i for i, q in rows if q > 0}
                            continue
                        update = O.line_update(obs)
                        if update:
                            cart[update[0]] = update[1]
                            if update[1] > 0:
                                carted.add(update[0])
                            continue
                        if len(arg_ids) <= 3 and (FD.OPEN.search(name) or name in FD.OPEN_ROLE.get(fam, ())):
                            opened |= arg_ids
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                order = {i: q for i, q in cart.items() if q > 0}
                runs.append({'agent': agent['agent_name'], 'task': body['task_id'], 'family': fam,
                             'validator': item['validator_hotkey'], 'passed': bool(body.get('passed')),
                             'category': body.get('failure_category') or ('correct' if body.get('passed') else None),
                             'termination': body.get('termination_code'), 'end_reason': body.get('end_reason'),
                             'placed': body.get('termination_code') == 'placed_order', 'cart': order,
                             'order': frozenset(order), 'pairs': pairs, 'seen': seen, 'seen_search': seen_search,
                             'opened': opened, 'carted': carted, 'steps': body.get('step_count'), 'events': events,
                             'first_event_step': first_event_step, 'tools': tools, 'eid': item['episode_result_id']})
    return runs


def annotate(runs):
    """Adds heard, held (per task), shape (per task), budget (messages, per task), accepted listings (per task)."""
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by_task.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set()
        r['classes'] = []
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            r['classes'].append(kind)
            if kind == 'requirement':
                r['heard'] |= props
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by_task.items()}
    shape, budget, accepted, passable, family = {}, {}, {}, {}, {}
    for t, g in by_task.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['passed'] and r['order'])
        if not sizes:
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
        budget[t] = max(len(r['pairs']) for r in g)
        accepted[t] = set().union(set(), *[r['order'] for r in g if r['passed'] and r['placed']])
        passable[t] = any(r['passed'] for r in g)
        family[t] = g[0]['family']
    return by_task, vocab, held, shape, budget, accepted, passable, family


def how(r, prop):
    forms = [P.asked_properties(m) for m, _ in r['pairs']]
    if any(f == {prop} for f in forms):
        return 'alone'
    return 'in a stack' if any(prop in f for f in forms) else 'never'
