"""The race judge for fork_2 v15 (G1, the shopper-message budget returned to the source), restated after the v15
reviews. Pre-registered in forks/fork_2/analysis/race53/preregistration-race53.md.

One agent (default `train`) against a control (default `sasu_v8`), from a race's public harvest:

- LS, lost slots (primary).
  - **Definition.** Tasks where a run of the agent asked fewer property questions than every control run of the
    task, minus the tasks where the reverse holds.
  - **Kinds.** The agent's lost-slot runs are reported by kind:
    - step-starved: the run sent no message;
    - gate: a non-interview message before the first cart write;
    - order-stage shared: a non-interview message after the first cart write, on a task where a control run sent one
      too;
    - unused: fewer messages than the world's most;
    - other.
  - **The null.** Every "control-like" field agent, measured the same way against the control. Control-like means
    property questions per run within 3% of the control's, and no non-interview message before a first cart write.
- G1-2: property questions, per world and overall, against the control. Tasks on which no harvested run sent a
  message are excluded.
- G1-3: runs with a non-interview message before the first cart write, against the control (a tripwire).
- G1-4: held-back properties heard, task-paired. Two classifiers:
  - frozen: `shopper_replies.reply_class`;
  - spread: a reply whose normalized text occurs in 5 or more tasks of the race is a pool reply; any other reply
    naming a property of the question, or of the task's question vocabulary, states it.

  A property is held back when it was stated to two or more runs of the task across the field.
- E-1 to E-3, the endgame:
  - E-1: runs that ended with no final order;
  - E-2: runs whose first finishing call carried a store note with 0 steps left;
  - E-3: runs whose cart went A → B → A in the 8 steps before the first finishing call.

  The step limit of a task is the largest step count any run of it reached.
- C-1, G1's predicted cost (a report). Passes and `process_requirement_missed` for the agent and the control, over
  all tasks.
  - **Why all tasks.** No proxy for a choose-stage step exists in public data: apart from agents that send such a
    message in most runs, no field agent sends a non-interview message before its first cart write (races 51 and
    52).
  - **What is reported beside it.** The agent's own runs that still send one, for example a model-sent
    choose-stage step from the ledger.

**How runs are read.**
- **Messages:** steps with a shopper reply.
- **Cart writes:** calls whose arguments name a listing and whose reply reads as a cart, a whole-selection success or
  a line update (`membership.cart_lines` with the `line_count` preference, and the replay engine's readers). No tool
  name is used for either.
- **Finishing calls:** the replay engine's role table (`ROLE`, `MODE_ROLE`).
- **Loud failures.** The script stops (exit 2) when a world has placed orders but no run with a cart write, no
  finishing call or no message. The likeliest cause is a world whose tool names the role table does not know.

**Pairing.**
- **All runs** come first, then the shared validator if there is one.
- **With no control,** every harvested agent with 150 or more runs serves as the control in turn, and LS is
  reported for each.

Usage: python3 -I -B g1_race_measures.py RAW [--agent train] [--control sasu_v8] [--json OUT]
"""
import argparse
import collections
import glob
import gzip
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'e2-judge', 'replay'))
sys.dont_write_bytecode = True
import engine51 as E  # noqa: E402
import failure_mechanisms as FMOD  # noqa: E402
import race_order_probe as O  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
STRICT = re.compile(r'^\s*(?:what|which) (.+?) would you like for (?:the |your |a |an |each )?(.+?)\s*\?\s*$', re.I | re.S)
LOOSE = re.compile(r"(?:what|which) (.+?) (?:you )?(?:would you like|would like|do you want|should|are you after|do you prefer)", re.I)
POOL = 5
WINDOW = 8


def cart_of(call):
    """The cart a call leaves, if it is a cart write: {listing: count}, else None."""
    args = call.get('args') or {}
    if not PID.search(json.dumps(args)):
        return None
    obs = E.unwrap(call.get('observation'))
    inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
    if isinstance(inner, dict):
        lines = O.M.cart_lines(inner)
        if lines is not None:
            return {i: q for i, q in lines}
        rows = E._whole_selection(args)
        if rows is not None and any(v is True for v in inner.values()):
            return {i: q for i, q in rows}
        up = E._line_update(inner)
        if up:
            return {'_update': up}
        if 'pid_ref' in inner and isinstance(inner.get('count_total'), int):
            return {'_update': (inner['pid_ref'], inner['count_total'])}
    return None


def has_note(obs):
    if isinstance(obs, dict):
        if isinstance(obs.get('refusal'), list) and obs['refusal']:
            return True
        vals = list(obs.values())
        if len(obs) == 2 and any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in vals) \
                and any(isinstance(v, dict) for v in vals):
            return True
    return False


def role_of(call):
    name = call.get('tool_name')
    if name in E.MODE_ROLE:
        key, modes = E.MODE_ROLE[name]
        return modes.get(str((call.get('args') or {}).get(key)))
    return E.ROLE.get(name)


def load(raw):
    selection = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    runs = []
    for agent in selection:
        path = f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path):
            continue
        doc = json.load(gzip.open(path))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                files = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not files:
                    continue
                body = json.load(gzip.open(files[0]))['body']
                msgs, carts, ends = [], [], []
                cart = {}
                for si, step in enumerate(body.get('interaction') or []):
                    for ci, call in enumerate(step.get('calls') or []):
                        got = cart_of(call)
                        if got is not None:
                            if '_update' in got:
                                i, q = got['_update']
                                cart = dict(cart, **{i: q})
                            else:
                                cart = got
                            carts.append((si, ci, frozenset((i, q) for i, q in cart.items() if q > 0)))
                        role = role_of(call)
                        if role in ('buy', 'refuse'):
                            ends.append((si, ci, role, has_note(call.get('observation'))))
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        msgs.append({'pos': (si, 0), 'text': text, 'reply': str(step['shopper_message'])})
                runs.append({'agent': agent['agent_name'], 'task': body['task_id'], 'world': body.get('family') or '',
                             'validator': (item.get('validator_hotkey') or '')[:6], 'passed': bool(body.get('passed')),
                             'category': body.get('failure_category'), 'term': body.get('termination_code'),
                             'steps': body.get('step_count') or 0, 'msgs': msgs, 'carts': carts, 'ends': ends})
    return runs


def check_worlds(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['world']].append(r)
    bad = []
    for w, g in sorted(by.items()):
        placed = sum(r['term'] == 'placed_order' for r in g)
        line = (f"{w[:8]}: runs {len(g)}, placed {placed}, with a cart write {sum(bool(r['carts']) for r in g)}, "
                f"with a finishing call {sum(bool(r['ends']) for r in g)}, with a message {sum(bool(r['msgs']) for r in g)}")
        print('  read:', line)
        if placed and (not any(r['carts'] for r in g) or not any(r['ends'] for r in g) or not any(r['msgs'] for r in g)):
            bad.append(w)
    if bad:
        print('ERROR: worlds with placed orders but no cart write, finishing call or message read: ' + ', '.join(bad))
        sys.exit(2)


def annotate(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    limit = {t: max(r['steps'] for r in g) for t, g in by.items()}
    budget = collections.defaultdict(int)
    for r in runs:
        budget[r['world']] = max(budget[r['world']], len(r['msgs']))
    spread = collections.defaultdict(set)
    norm = lambda t: ' '.join(re.sub(r'[^a-z ]+', ' ', re.sub(r'p-[0-9a-f]{12}', 'P', (t or '').lower())).split())
    for r in runs:
        for m in r['msgs']:
            spread[norm(m['reply'])].add(r['task'])
    vocab = {}
    for t, g in by.items():
        vocab[t] = sorted({p for r in g for m in r['msgs'] for p in loose_props(m['text']) + frozen_props(m['text']) if 2 < len(p) < 40},
                          key=len, reverse=True)
    for r in runs:
        first = r['carts'][0][:2] if r['carts'] else (10 ** 9, 0)
        r['n'] = len(r['msgs'])
        r['nq'] = sum(1 for m in r['msgs'] if frozen_props(m['text']))
        r['pre_np'] = sum(1 for m in r['msgs'] if m['pos'] < first and not STRICT.match(m['text']))
        r['post_np'] = sum(1 for m in r['msgs'] if m['pos'] >= first and not STRICT.match(m['text']))
        r['budget'] = budget[r['world']]
        r['limit'] = limit[r['task']]
        r['heard_spread'] = set()
        for m in r['msgs']:
            if len(spread[norm(m['reply'])]) >= POOL:
                continue
            low = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', m['reply'].lower()).split())
            labels = loose_props(m['text']) or frozen_props(m['text']) or vocab[r['task']]
            hits = sorted((pos, -len(p), p) for p in labels for pos in [word_at(p, low)] if pos is not None)
            if hits:
                r['heard_spread'].add(hits[0][2])
    for t, g in by.items():
        count = collections.Counter(p for r in g for p in r['heard_spread'])
        held = {p for p, n in count.items() if n >= 2}
        for r in g:
            r['held_spread'] = held
    return by


def frozen_props(text):
    return [p for _, ps in FMOD.asked(text) for p in ps]


def loose_props(text):
    m = LOOSE.search(str(text or '').split('?')[0])
    if not m:
        return []
    return [p.strip().lower() for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', m.group(1)) if p.strip() and len(p.strip()) < 40]


def word_at(label, text):
    m = re.search(r'(?<![a-z])' + re.escape(label) + r'(?![a-z])', text)
    return m.start() if m else None


def lost_slots(by, x, y):
    tx = ty = 0
    kinds = collections.Counter()
    for t, g in by.items():
        a = [r for r in g if r['agent'] == x]
        b = [r for r in g if r['agent'] == y]
        if not a or not b:
            continue
        fa = [r for r in a if r['nq'] < min(s['nq'] for s in b)]
        fb = [r for r in b if r['nq'] < min(s['nq'] for s in a)]
        tx += bool(fa) and not fb
        ty += bool(fb) and not fa
        for r in fa:
            if r['n'] == 0:
                kinds['step-starved'] += 1
            elif r['pre_np']:
                kinds['gate'] += 1
            elif r['post_np'] and any(s['post_np'] for s in b):
                kinds['order-stage shared'] += 1
            elif r['n'] < r['budget']:
                kinds['unused'] += 1
            else:
                kinds['other'] += 1
    return tx - ty, tx, ty, kinds


def endgame(r):
    e1 = r['term'] == 'no_final_order'
    first = r['ends'][0] if r['ends'] else None
    e2 = bool(first and first[3] and r['limit'] - (first[0] + 1) <= 0)
    e3 = False
    if first:
        states = [s for si, ci, s in r['carts'] if (si, ci) < first[:2] and si >= first[0] - WINDOW]
        e3 = any(states[i] == states[i + 2] and states[i + 1] != states[i] for i in range(len(states) - 2))
    return e1, e2, e3


def measure(by, runs, x, y, label):
    out = {'pairing': label}
    xs = [r for r in runs if r['agent'] == x]
    ys = [r for r in runs if r['agent'] == y]
    print(f'== {label}: {x} {len(xs)} runs, {y} {len(ys)} runs')
    ls, tx, ty, kinds = lost_slots(by, x, y)
    qy = statistics.mean(r['nq'] for r in ys) if ys else 0
    null = []
    for a in sorted({r['agent'] for r in runs} - {x, y}):
        g = [r for r in runs if r['agent'] == a]
        qa = statistics.mean(r['nq'] for r in g)
        if qy and abs(qa - qy) / qy <= 0.03 and not any(r['pre_np'] for r in g):
            null.append((a, lost_slots(by, a, y)[0]))
    bar = max((v for _, v in null), default=None)
    print(f'   LS {ls} (tasks {x}-only {tx}, {y}-only {ty}); kinds {dict(kinds)}; field null {sorted(v for _, v in null)} '
          f'(n={len(null)}); bar (field maximum) {bar}; ' + ('PASS' if bar is not None and ls <= bar else 'FAIL' if bar is not None else 'no null'))
    out.update(ls=ls, ls_tasks=[tx, ty], ls_kinds=dict(kinds), ls_null=null, ls_bar=bar)
    silent = {t for t, g in by.items() if not any(r['n'] for r in g)}
    per = collections.defaultdict(lambda: [0, 0])
    for r in xs + ys:
        if r['task'] in silent:
            continue
        per[r['world'][:8]][0 if r['agent'] == x else 1] += r['nq']
    tot = [sum(v[0] for v in per.values()), sum(v[1] for v in per.values())]
    pct = 100.0 * (tot[0] - tot[1]) / tot[1] if tot[1] else 0.0
    print(f"   G1-2 property questions {tot[0]} against {tot[1]} ({pct:+.1f}%; bar -2%) " + ('PASS' if pct >= -2.0 else 'FAIL')
          + ' | per world ' + ', '.join(f'{w} {a}/{b}' for w, (a, b) in sorted(per.items())))
    out.update(g12=[tot[0], tot[1], round(pct, 2)], g12_world=dict(per))
    gx, gy = sum(bool(r['pre_np']) for r in xs), sum(bool(r['pre_np']) for r in ys)
    print(f'   G1-3 runs with a non-interview message before the first cart write: {gx} against {gy} (bar: at most {gy} + 2) '
          + ('PASS' if gx <= gy + 2 else 'FAIL'))
    out.update(g13=[gx, gy])
    for cls, heard, held in (('spread', 'heard_spread', 'held_spread'),):
        diffs = []
        for t, g in by.items():
            a = [r for r in g if r['agent'] == x]
            b = [r for r in g if r['agent'] == y]
            if not a or not b or not a[0][held]:
                continue
            share = lambda rs: statistics.mean(len(r[held] & r[heard]) / len(r[held]) for r in rs)
            diffs.append(share(a) - share(b))
        if diffs:
            print(f'   G1-4 ({cls} classifier) held-back heard, task-paired: {100 * statistics.mean(diffs):+.1f} points over {len(diffs)} tasks '
                  f'(report only; the frozen classifier: heard_by_shape.py)')
            out[f'g14_{cls}'] = [round(100 * statistics.mean(diffs), 2), len(diffs)]
    for who, g in ((x, xs), (y, ys), ('field', [r for r in runs if r['agent'] not in (x, y)])):
        e = [endgame(r) for r in g]
        print(f'   endgame {who}: E-1 no final order {sum(v[0] for v in e)}, E-2 noted first finish with 0 left {sum(v[1] for v in e)}, '
              f'E-3 A-B-A cart before the first finish {sum(v[2] for v in e)} (of {len(g)} runs)')
        out[f'endgame_{who}'] = [sum(v[0] for v in e), sum(v[1] for v in e), sum(v[2] for v in e), len(g)]
    for who, g in ((x, xs), (y, ys)):
        print(f'   C-1 {who}: passed {sum(r["passed"] for r in g)} of {len(g)}, '
              f'process_requirement_missed {sum(r["category"] == "process_requirement_missed" for r in g)}, '
              f'runs with a non-interview message before the first cart write {sum(bool(r["pre_np"]) for r in g)} (report)')
        out[f'c1_{who}'] = [sum(r['passed'] for r in g), len(g), sum(r['category'] == 'process_requirement_missed' for r in g)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agent', default='train')
    ap.add_argument('--control', default='sasu_v8')
    ap.add_argument('--json')
    args = ap.parse_args()
    runs = load(args.raw)
    print(f'{os.path.basename(os.path.dirname(args.raw.rstrip("/")))}: {len(runs)} runs, {len({r["agent"] for r in runs})} agents')
    check_worlds(runs)
    by = annotate(runs)
    agents = collections.Counter(r['agent'] for r in runs)
    if args.agent not in agents:
        print(f'ERROR: {args.agent} has no run in this harvest')
        sys.exit(2)
    results = []
    if args.control in agents:
        results.append(measure(by, runs, args.agent, args.control, 'all runs'))
        shared = {r['validator'] for r in runs if r['agent'] == args.agent} & {r['validator'] for r in runs if r['agent'] == args.control}
        for v in sorted(shared):
            sub = [r for r in runs if r['agent'] not in (args.agent, args.control) or r['validator'] == v]
            sub_by = collections.defaultdict(list)
            for r in sub:
                sub_by[r['task']].append(r)
            results.append(measure(sub_by, sub, args.agent, args.control, f'shared validator {v}'))
        if not shared:
            print('   (no shared validator: the all-runs pairing stands alone)')
    else:
        print(f'   no {args.control} in this harvest: every agent with 150 or more runs is the control in turn')
        for c in sorted(a for a, n in agents.items() if n >= 150 and a != args.agent):
            results.append(measure(by, runs, args.agent, c, f'all runs, control {c}'))
    if args.json:
        json.dump(results, open(args.json, 'w'), indent=1, default=list)


if __name__ == '__main__':
    main()
