"""K4-K5 interview analysis for fork_3 (v6 plan, sections 4 and 6; input to v7). Offline: no model, no store tool, no
network. Reads the recorded one-seed runs of v0, v4 and v5 on the long-basket replica cells K4 and K5 and follows each
hidden requirement through the interview funnel:

  planned   the agent's question plan (the KM_PLAN call, "You choose the questions a shopping agent ...") holds a pick
            for the goal's item that names the requirement's property. The pick is quoted with its rank in the item's
            list and its hint. "full" / "word" use the replica shopper's own test (SubjectShopper._names): every content
            word of the field or an alias, or only its distinguishing word (a twin such as "pack size" for pack type).
            The table the plan saw (ATTRIBUTE KEYS SEEN) is read too: was the property a listed key of the goal's aisle,
            carried by how many read listings, with how many distinct values.
  asked     a message the shopper received lists the property (RW.listed_properties + SubjectShopper._names), and the
            basket routed it to this goal (world `routed`, ReplicaBasket.part_for). A message naming the property but
            routed to another goal is counted apart.
  revealed  a reply routed to this goal is one of the requirement's recorded reveal texts (ReplicaBasket._reveal_text:
            `reveal` or a key of `reveals`; the rule of Kevin's outcomes-Codex.py). The reply kind is the shopper_log's
            (recorded, hidden_need, generic, subject_decoy, pacing, confused). A broader check (kind hidden_need, or the
            field named in the reply, SubjectShopper._is_reveal) is printed beside it.
  heard     the agent's KM_HEAR call ("A shopping agent asked a shopper some questions. Read each answer.") returned a
            need for the goal's item on that property or with that value.
  pick      the order line of the goal's aisle (as the basket judge assigns it). Does the listing's catalogue record
            state the requirement's value for its field (fact check, validated below against the labelled orders)?
            After the reveal: searches whose query holds the value, and cart writes for the goal's aisle (a swap).
  verdict   the goal's category and the basket's completeness (episodes.jsonl verdict, checked against the world's).

Aggregates per version: the funnel, plan status x outcome, the messages spent on goals without hidden needs or on
other properties, pacing replies, the message budget left unused, and the plan prompt's prior ("carried by most read
listings, several values") on hidden vs asked keys. The disclosure count is asserted equal to Kevin's 2 of 14 per
version. A last section sends "What <field> would you like for the <item>?" to each goal's replica SubjectShopper
(a pure function of the recorded task data; REPLICA_SHOPPER_SEED as in the runs, default 0) to see whether naming
the property alone would have revealed it. Nothing in tests/ or forks/fork_1/ is modified.

usage (from private/oro):
  python3 -I -B forks/fork_3/analysis/v6-prep/interview-k4k5/interview_k4k5.py [LOCAL_RUNS_ROOT] \
      > forks/fork_3/analysis/v6-prep/interview-k4k5/interview_k4k5.out
LOCAL_RUNS_ROOT defaults to ../../local-runs (the folder holding kevin-2026-12-14/ and anthony-2026-12-15/).
"""
import collections
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[5]          # private/oro
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW                     # noqa: E402  (read-only use)
import replica_basket as RB                        # noqa: E402  (read-only use)

RUNS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parents[1] / 'local-runs'
VERSIONS = {'v0': 'kevin-2026-12-14/f3v0/{cell}-f3v0-s0',
            'v4': 'anthony-2026-12-15/f3v4/{cell}-f3v4-s0',
            'v5': 'anthony-2026-12-15/f3v5/{cell}-f3v5-s0'}
CELLS = ('K4', 'K5')
PLAN_HEAD = 'You choose the questions a shopping agent'
HEAR_HEAD = 'A shopping agent asked a shopper some questions. Read each answer.'
SS = RW.SubjectShopper
STORE = RW.Store.get()
TASKS = STORE.tasks


# ------------------------------------------------------------------------------------------------ small readers
def text_of(content):
    return content if isinstance(content, str) else ''.join(x.get('text', '') for x in content or [])


def object_in(text):
    try:
        return json.loads(text[text.index('{'):text.rindex('}') + 1])
    except (ValueError, AttributeError):
        return {}


def norm(text):
    return re.sub(r'[\s_\-]+', ' ', str(text).casefold()).strip()


def short(text, n=110):
    text = str(text)
    return text if len(text) <= n else text[:n - 3] + '...'


def model_calls(folder):
    """{episode: [call]}, each call with its kind (plan / hear / other), input, output text and parsed object."""
    out = collections.defaultdict(list)
    with (folder / 'calls.jsonl').open() as f:
        for r in map(json.loads, f):
            msgs = r['request']['messages']
            head = text_of(msgs[0]['content'])
            kind = 'plan' if PLAN_HEAD in head[:200] else 'hear' if HEAR_HEAD in head[:200] else 'other'
            choice = ((r.get('response') or {}).get('choices') or [{}])[0]
            output = (choice.get('message') or {}).get('content') or ''
            out[r['episode']].append({'kind': kind, 'input': text_of(msgs[-1]['content']), 'output': output,
                                      'parsed': object_in(output), 'finish': choice.get('finish_reason'),
                                      'elapsed': r.get('elapsed'), 'model': r.get('model')})
    return out


def parse_items(seat):
    block = seat.partition('ITEMS:\n')[2]
    items = {}
    for line in block.splitlines():
        m = re.match(r'item (\d+): (.+?)(?: - settled by the request: (.*))?$', line.strip())
        if not m:
            if items:
                break
            continue
        items[int(m.group(1))] = (m.group(2).strip(), (m.group(3) or '').strip())
    return items


def parse_keys(seat):
    """{category: [(key, carried, total, distinct, values)]} from the plan's ATTRIBUTE KEYS SEEN block."""
    table, cat = collections.defaultdict(list), None
    for line in seat.partition('ATTRIBUTE KEYS SEEN:\n')[2].splitlines():
        m = re.match(r'category ([\'"])(.+)\1:$', line.strip())   # repr() of the name: double quotes if it holds '
        if m:
            cat = m.group(2)
            continue
        m = re.match(r'\s+\d+\. (.+?) \(carried by (\d+) of (\d+) read listings; (\d+) different values?\): (.*)$', line)
        if m and cat:
            table[cat].append((m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)))
    return table


# ------------------------------------------------------------------------------------------------ requirement tests
def labels_of(need):
    return [l for l in [need.get('field', '')] + list(need.get('aliases') or []) if l]


def name_class(name, need):
    """The replica shopper's test of a listed name against a held-back need: full / word / none."""
    return SS._names(name, need)


def message_names(text, need):
    """How a message names the need: the best class over its listed properties (what the subject shopper reads),
    and whether the hearing rule (RW.names_property over the whole text) would count it."""
    order = {'full': 2, 'word': 1, 'none': 0}
    listed = RW.listed_properties(text)
    best = max((name_class(name, need) for name in listed), key=order.get, default='none')
    hear_rule = any(RW.names_property(text, label) for label in labels_of(need))
    return best, hear_rule, listed


def values_of(need):
    return [v for v in {str(need.get('value') or '')} | set(need.get('value_variants') or {}) if v]


def facts_of(ident):
    entry = STORE.catalogue.get(ident) or {}
    return (entry.get('detail') or {}).get('facts') or {}


def fact_check(ident, need):
    """True / False if the listing's record states the need's field and its value is (not) among the stated ones;
    None if no fact key names the field."""
    facts = {norm(k): str(v) for k, v in facts_of(ident).items()}
    wanted = {norm(l) for l in labels_of(need)}
    keys = [k for k in facts if k in wanted] or \
           [k for k in facts if any(all(w in k.split() for w in l.split()) for l in wanted)]
    if not keys:
        return None
    stated = ' | '.join(facts[k] for k in keys).casefold()
    return any(re.search(r'(?<![\w-])' + re.escape(v.casefold()) + r'(?![\w-])', stated) for v in values_of(need))


def stated_value(ident, need):
    facts = {norm(k): str(v) for k, v in facts_of(ident).items()}
    wanted = {norm(l) for l in labels_of(need)}
    hit = [f'{k}={facts[k]}' for k in facts if k in wanted]
    return '; '.join(hit) if hit else '(field not stated)'


def query_holds_value(query, need):
    q = norm(query)
    return any(re.search(r'(?<![\w-])' + re.escape(norm(v)) + r'(?![\w-])', q) for v in values_of(need))


def correct_ids(goal):
    out = []
    for key, label in ((TASKS[goal].get('labels') or {}).get('orders') or {}).items():
        lines = json.loads(key)
        if len(lines) == 1 and label.get('category') == 'correct':
            out.append(lines[0][0])
    return out


def pick_label(goal, ident):
    label = ((TASKS[goal].get('labels') or {}).get('orders') or {}).get(json.dumps([[ident, 1]], separators=(',', ':')))
    return (label or {}).get('category', 'unlabelled')


# ------------------------------------------------------------------------------------------------ one basket
def intended_item(text, items):
    """The agent's item a message is about: the item whose name shares most words with the text after its last
    'for the' (the agent's question form), else with the whole text."""
    tail = re.split(r'\bfor the\b', str(text))[-1]
    scores = {n: len(RB._words(tail) & RB._words(name)) for n, (name, _) in items.items()}
    best = max(scores, key=lambda n: (scores[n], -n), default=None)
    return best if best is not None and scores[best] > 0 else None


def map_items(items, goals):
    """{item number: goal}: the goal whose kind and aisle words the item name shares most (ReplicaBasket's routing
    words), ties and zero scores falling back to the request order."""
    kinds = {g: RB._words(RW.L.GoalSpec.load(g).kind) | RB._words(RB.aisle_of(g, STORE)) for g in goals}
    taken, out = set(), {}
    for number in sorted(items):
        scores = {g: len(RB._words(items[number][0]) & kinds[g]) for g in goals if g not in taken}
        if not scores:
            continue
        best = max(scores, key=lambda g: (scores[g], -goals.index(g)))
        if scores[best] == 0 and number - 1 < len(goals) and goals[number - 1] not in taken:
            best = goals[number - 1]
        out[number] = best
        taken.add(best)
    return out


def read_basket(version, cell, folder, episode, calls):
    task = episode['task']
    goals = task.split('+')
    w = json.loads((folder / 'worlds' / f'X0-{task}.json').read_text())
    assert w['variants'] == ['text_records', 'wrapped_observations', 'renamed_contract', 'pacing_shopper',
                             'subject_shopper'], w['variants']
    verdict = episode['verdict']['details'][0]
    categories = {p['task']: p['category'] for p in verdict['parts']}
    assert categories == {p['task']: p['category'] for p in w['basket_verdict']['parts']}
    aisles = {g: RB.aisle_of(g, STORE) for g in goals}

    plans = [c for c in calls if c['kind'] == 'plan']
    hears = [c for c in calls if c['kind'] == 'hear']
    seat = plans[-1]['input'] if plans else next((c['input'] for c in calls if 'ITEMS:\nitem 1:' in c['input']), '')
    items = parse_items(seat)
    item_of_goal = map_items(items, goals)
    item_of = {g: n for n, g in item_of_goal.items()}
    keys = parse_keys(plans[-1]['input']) if plans else {}
    plan_obj = next((c['parsed'] for c in reversed(plans) if isinstance(c['parsed'].get('ask'), list)), {})
    picks = collections.defaultdict(list)
    for p in plan_obj.get('ask') or []:
        if isinstance(p, dict):
            try:
                picks[int(p.get('item') or 1)].append((str(p.get('label') or ''), str(p.get('hint') or '')))
            except (TypeError, ValueError):
                pass
    plan_state = ('nonempty' if plan_obj.get('ask') else
                  f'EMPTY (finish={plans[-1]["finish"]}, {plans[-1]["elapsed"]}s)' if plans else 'no plan call')

    # messages, their steps, routing and replies
    contact_steps = [i for i, c in enumerate(w['canonical_calls']) if c['name'] == 'contact_customer']
    kinds = {row['message_index']: row.get('kind') for row in w['shopper_log']}
    messages = []
    for i, text in enumerate(w['messages']):
        meant = intended_item(text, items)
        listed = RW.listed_properties(text)
        rank = next(((r, bool(h)) for r, (label, h) in enumerate(picks.get(meant, []), 1)
                     if listed and norm(label) == norm(listed[0])), None)
        messages.append({'i': i, 'text': text, 'goal': w['routed'][i], 'kind': kinds.get(i), 'reply': w['replies'][i],
                         'step': contact_steps[i] if i < len(contact_steps) else None, 'listed': listed,
                         'named_count': RW.named_count(text), 'item': meant, 'meant': item_of_goal.get(meant),
                         'plan_rank': rank})
    # final pick per goal
    order = w['orders'][-1] if w['orders'] else None
    pick = {}
    for line in (order or {}).get('lines') or []:
        if int(line.get('how_many') or 0) > 0:
            aisle = RB._row(STORE, line['id']).get('aisle_name')
            for g in goals:
                if aisles[g] == aisle:
                    pick.setdefault(g, line['id'])
    # cart writes and searches with their steps
    writes = [(i, c['args']) for i, c in enumerate(w['canonical_calls']) if c['name'] == 'put_quantity']
    searches = [(i, next((v for v in c['args'].values() if isinstance(v, str)), ''))
                for i, c in enumerate(w['canonical_calls']) if c['name'] == 'find_goods']
    seen_blob = json.dumps(w['canonical_observations'])

    reqs = []
    for g in goals:
        for need in TASKS[g].get('hidden_needs') or []:
            n = item_of.get(g)
            item_picks = picks.get(n, [])
            ranked = [(r, label, hint, name_class(label, need)) for r, (label, hint) in enumerate(item_picks, 1)]
            full = [x for x in ranked if x[3] == 'full']
            word = [x for x in ranked if x[3] == 'word']
            key_rows = [row for row in keys.get(aisles[g], []) if name_class(row[0], need) == 'full']
            asked, elsewhere, other_item, hear_only = [], [], [], []
            for m in messages:
                cls, hear_rule, _ = message_names(m['text'], need)
                if cls == 'none':
                    if hear_rule and m['goal'] == g:
                        hear_only.append(m)
                    continue
                if m['goal'] == g:
                    asked.append((m, cls, hear_rule))
                elif m['meant'] == g:
                    elsewhere.append((m, cls, hear_rule))
                else:
                    other_item.append((m, cls, hear_rule))
            routed_here = [m for m in messages if m['goal'] == g]
            revealed = [m for m in routed_here if RB._reveal_text(m['reply'], need)]
            broad = [m for m in routed_here if m['kind'] == 'hidden_need' or SS._is_reveal(m['reply'], need)]
            heard = []
            for c in hears:
                for e in c['parsed'].get('needs') or []:
                    if not isinstance(e, dict):
                        continue
                    prop, _, value = str(e.get('need') or '').partition(':')
                    try:
                        same_item = int(e.get('item') or 1) == n
                    except (TypeError, ValueError):
                        same_item = False
                    if same_item and (any(RW.names_property(prop, l) for l in labels_of(need))
                                      or query_holds_value(value, need)):
                        heard.append(str(e.get('need')))
            ident = pick.get(g)
            after = revealed[0]['step'] if revealed else None
            goal_writes = [(s, a) for s, a in writes if RB._row(STORE, a.get('article')).get('aisle_name') == aisles[g]]
            reqs.append({
                'version': version, 'cell': cell, 'basket': task, 'goal': g, 'kind': RW.L.GoalSpec.load(g).kind,
                'field': need['field'], 'value': need['value'], 'item': n, 'item_name': (items.get(n) or ('?',))[0],
                'plan_state': plan_state, 'item_picks': ranked, 'plan_full': full, 'plan_word': word,
                'key_rows': key_rows, 'asked': asked, 'elsewhere': elsewhere, 'other_item': other_item,
                'hear_only': hear_only, 'routed_here': routed_here,
                'revealed': revealed, 'broad': broad, 'heard': heard, 'pick': ident,
                'pick_ok': fact_check(ident, need) if ident else None,
                'pick_category': pick_label(g, ident),
                'pick_stated': stated_value(ident, need) if ident else '(no line)',
                'searched_after': [q for s, q in searches if after is not None and s > after and query_holds_value(q, need)],
                'searches_after': sum(1 for s, _ in searches if after is not None and s > after),
                'writes_before': [a for s, a in goal_writes if after is not None and s < after],
                'writes_after': [a for s, a in goal_writes if after is not None and s > after],
                'goal_writes': goal_writes,
                'correct_seen': [i for i in correct_ids(g) if i in seen_blob],
                'correct_ids': correct_ids(g),
                'category': categories.get(g), 'complete': bool(verdict.get('complete')),
                'goal_needs': len(TASKS[g]['hidden_needs']),
            })
    basket = {'version': version, 'cell': cell, 'task': task, 'goals': goals, 'messages': messages,
              'limit': w['message_limit'], 'refused': w['refused_messages'], 'plan_state': plan_state,
              'complete': bool(verdict.get('complete')), 'categories': categories, 'item_of': item_of, 'items': items,
              'positional': all(item_of.get(g) == k for k, g in enumerate(goals, 1)),
              'needs': {g: TASKS[g].get('hidden_needs') or [] for g in goals}, 'picks': picks, 'keys': keys,
              'aisles': aisles}
    return basket, reqs


# ------------------------------------------------------------------------------------------------ checks and output
def validate_fact_check():
    """The fact check against the labelled single-line orders of the seven goals with hidden needs: a correct order
    should state every hidden value; a needs_not_found order should miss at least one."""
    print('## Fact check validated on the labelled orders (task: correct orders stating each need | '
          'needs_not_found orders missing >= 1 need)')
    for g in sorted(t for t in TASKS if TASKS[t].get('hidden_needs')):
        needs = TASKS[g]['hidden_needs']
        orders = (TASKS[g].get('labels') or {}).get('orders') or {}
        rows = [(json.loads(k)[0][0], lab.get('category')) for k, lab in orders.items() if len(json.loads(k)) == 1]
        ok = [i for i, c in rows if c == 'correct']
        nnf = [i for i, c in rows if c == 'needs_not_found']
        per = ', '.join(f"{n['field']}={n['value']}: {sum(fact_check(i, n) is True for i in ok)}/{len(ok)}" for n in needs)
        miss = sum(any(fact_check(i, n) is not True for n in needs) for i in nnf)
        print(f'  {g} {RW.L.GoalSpec.load(g).kind:10s} correct: {per} | needs_not_found missing one: {miss}/{len(nnf)}')
    print()


def fmt_pick(x):
    r, label, hint, cls = x
    return f'#{r} "{label}"' + (f' (hint: "{short(hint, 60)}")' if hint else '') + ('' if cls == 'full' else f' [{cls}]')


def print_requirement(q):
    print(f"  - {q['goal']} {q['kind']} | hidden: {q['field']} = {q['value']} | agent item {q['item']} "
          f"({q['item_name']})")
    if q['plan_state'] != 'nonempty':
        print(f"      planned : no plan output ({q['plan_state']})")
    else:
        first = fmt_pick(q['item_picks'][0]) if q['item_picks'] else '(none)'
        where = '; '.join(fmt_pick(x) for x in q['plan_full'] + q['plan_word']) or 'NOT PLANNED'
        print(f"      planned : {where} of {len(q['item_picks'])} picks for the item; item's first pick {first}")
    kr = q['key_rows']
    print('      key seen: ' + ('; '.join(f'"{k}" carried {c}/{t}, {d} values: {short(v, 70)}' for k, c, t, d, v in kr)
                               if kr else 'not a listed key of the aisle in the plan input'))
    if q['asked']:
        for m, cls, hr in q['asked']:
            print(f"      asked   : M{m['i']} \"{m['text']}\" -> routed here, names it [{cls}{', hear-rule' if hr else ''}]"
                  f" -> {m['kind']}: \"{short(m['reply'], 100)}\"")
    else:
        sent = '; '.join(f"M{m['i']} \"{short(m['text'], 70)}\" -> {m['kind']}" for m in q['routed_here'])
        print('      asked   : NO' + (f" (messages routed to this goal: {sent})" if sent else ' (no message routed to this goal)'))
    for m in q['hear_only']:
        print(f"      hear-rule only: M{m['i']} \"{m['text']}\" shares a word prefix with the field; the shopper reads no "
              f"hidden property in it")
    for m, cls, hr in q['elsewhere']:
        print(f"      ROUTED ELSEWHERE: M{m['i']} \"{m['text']}\" was meant for this goal and routed to {m['goal']}")
    for m, cls, hr in q['other_item']:
        print(f"      (same property asked for another item: M{m['i']} \"{m['text']}\" -> {m['goal']})")
    rv = 'YES M' + ','.join(str(m['i']) for m in q['revealed']) if q['revealed'] else 'no'
    br = 'YES M' + ','.join(str(m['i']) for m in q['broad']) if q['broad'] else 'no'
    print(f"      revealed: {rv} (broad check: {br}); agent heard: {'; '.join(q['heard']) or 'no'}")
    ok = {True: 'yes', False: 'NO', None: 'NO (field absent)'}[q['pick_ok']]
    print(f"      pick    : {q['pick']} ({q['pick_category']} in the labels) states {q['pick_stated']} -> satisfies: {ok}")
    if q['revealed']:
        print(f"      after reveal: {q['searches_after']} searches, {len(q['searched_after'])} with the value "
              f"{[short(s, 50) for s in q['searched_after'][:3]]}; cart writes for the aisle before/after: "
              f"{len(q['writes_before'])}/{len(q['writes_after'])}")
    print(f"      labelled-correct listings seen by the agent: {len(q['correct_seen'])}/{len(q['correct_ids'])}")
    print(f"      goal verdict: {q['category']}; basket complete: {q['complete']}")


def message_class(m, basket):
    needs = basket['needs'][m['goal']]
    if m['kind'] == 'pacing':
        cls = 'pacing reply'
    elif not needs:
        cls = 'goal without hidden needs'
    elif any(message_names(m['text'], n)[0] == 'full' for n in needs):
        cls = 'names a hidden need of its goal'
    elif any(message_names(m['text'], n)[0] == 'word' for n in needs):
        cls = 'names a twin of a hidden need'
    else:
        cls = 'other property of a goal with needs'
    return cls


def main():
    print(__doc__.split('\n\n')[0])
    print(f'runs root: {RUNS}\n')
    validate_fact_check()
    all_reqs, all_baskets = {}, {}
    for v, pattern in VERSIONS.items():
        digest = sha256((ROOT / f'forks/fork_3/agent_{v}.py').read_bytes()).hexdigest()
        reqs, baskets = [], []
        for cell in CELLS:
            folder = RUNS / pattern.format(cell=cell)
            plan = json.loads((folder / 'plan.json').read_text())
            assert plan['artifacts']['X0'][1] == digest, (v, cell)
            calls = model_calls(folder)
            for e in map(json.loads, (folder / 'episodes.jsonl').read_text().splitlines()):
                b, r = read_basket(v, cell, folder, e, calls[e['episode']])
                baskets.append(b)
                reqs += r
        all_reqs[v], all_baskets[v] = reqs, baskets

        print('=' * 118)
        print(f'# {v} (agent_{v}.py sha256 {digest[:12]}..., matched in every plan.json)')
        print('=' * 118)
        for b in baskets:
            marked = [g for g in b['goals'] if b['needs'][g]]
            print(f"\n## {v} {b['cell']} {b['task']}  complete={b['complete']}  plan={b['plan_state']}"
                  f"  item map {'= request order' if b['positional'] else str(b['item_of'])}")
            print('   goals: ' + ', '.join(f"{g} {RW.L.GoalSpec.load(g).kind}"
                                          f"{' [' + ', '.join(n['field'] + '=' + n['value'] for n in b['needs'][g]) + ']' if b['needs'][g] else ''}"
                                          f" -> {b['categories'].get(g)}" for g in b['goals']))
            for m in b['messages']:
                rank = (f"plan #{m['plan_rank'][0]}{' hinted' if m['plan_rank'][1] else ''}" if m['plan_rank']
                        else 'not a plan pick')
                print(f"   M{m['i']} step {m['step']}: \"{m['text']}\" -> {m['goal']} | {m['kind']} | "
                      f"\"{short(m['reply'], 90)}\" | {message_class(m, b)} | item {m['item']}, {rank}")
            print(f"   messages sent {len(b['messages'])} of {b['limit']}; refused {len(b['refused'])}")
            if not marked:
                print('   (no goal with a hidden need)')
            for q in [q for q in reqs if q['basket'] == b['task'] and q['cell'] == b['cell']]:
                print_requirement(q)
        print()

    # -------------------------------------------------------------------------------------------- aggregates
    print('=' * 118)
    print('# Aggregates (K4 + K5, seed 0; one row per hidden requirement of a goal in a basket)')
    print('=' * 118)
    kevin = {'v0': 2, 'v4': 2, 'v5': 2}
    for v in VERSIONS:
        reqs, baskets = all_reqs[v], all_baskets[v]
        c = collections.Counter()
        for q in reqs:
            c['requirements'] += 1
            planned = q['plan_state'] == 'nonempty' and bool(q['plan_full'])
            c['plan output nonempty'] += q['plan_state'] == 'nonempty'
            c['planned (full name)'] += planned
            c['planned as a twin only'] += q['plan_state'] == 'nonempty' and not q['plan_full'] and bool(q['plan_word'])
            c['planned as the item first pick'] += planned and q['plan_full'][0][0] == 1
            c['planned at rank <= 2'] += planned and q['plan_full'][0][0] <= 2
            c['planned with a hint'] += planned and any(x[2] for x in q['plan_full'])
            c['key carried by >= half, >= 2 values'] += any(2 * k[1] >= k[2] and k[3] >= 2 for k in q['key_rows'])
            c['key listed in the plan input'] += bool(q['key_rows'])
            c['goal got any message'] += bool(q['routed_here'])
            c['asked (routed here, names it)'] += bool(q['asked'])
            c['asked, full name'] += any(cls == 'full' for _, cls, _ in q['asked'])
            c['named but routed elsewhere'] += bool(q['elsewhere']) and not q['asked']
            c['hear-rule-only match (not asked)'] += bool(q['hear_only']) and not q['asked']
            c['revealed (Kevin rule)'] += bool(q['revealed'])
            c['revealed (broad)'] += bool(q['broad'])
            c['heard by the agent'] += bool(q['heard'])
            c['pick satisfies'] += q['pick_ok'] is True
            c['pick satisfies, not revealed'] += q['pick_ok'] is True and not q['revealed']
            c['revealed and pick satisfies'] += bool(q['revealed']) and q['pick_ok'] is True
            c['goal correct'] += q['category'] == 'correct'
            c['labelled-correct listing seen'] += bool(q['correct_seen'])
            c['basket complete (per requirement row)'] += q['complete']
        goals = {(q['cell'], q['goal']): q for q in reqs}
        gc = sum(q['category'] == 'correct' for q in goals.values())
        print(f"\n## {v}: {c['requirements']} hidden requirements on {len(goals)} goals; goals correct {gc}/{len(goals)}")
        for k in ['plan output nonempty', 'key listed in the plan input', 'planned (full name)', 'planned as a twin only',
                  'planned as the item first pick', 'planned at rank <= 2', 'planned with a hint',
                  'key carried by >= half, >= 2 values', 'goal got any message',
                  'asked (routed here, names it)', 'asked, full name', 'named but routed elsewhere',
                  'hear-rule-only match (not asked)',
                  'revealed (Kevin rule)', 'revealed (broad)', 'heard by the agent', 'revealed and pick satisfies',
                  'pick satisfies', 'pick satisfies, not revealed', 'labelled-correct listing seen', 'goal correct',
                  'basket complete (per requirement row)']:
            print(f'   {k:36s} {c[k]:3d}')
        assert c['revealed (Kevin rule)'] == kevin[v], (v, c['revealed (Kevin rule)'])
        print(f"   disclosure check: {c['revealed (Kevin rule)']} of {c['requirements']} = Kevin's {kevin[v]} of 14")

        # plan status x what the interview did with the requirement
        table = collections.Counter()
        for q in reqs:
            if q['plan_state'] != 'nonempty':
                row = 'no plan output'
            elif q['plan_full']:
                row = 'planned #1' if q['plan_full'][0][0] == 1 else 'planned #2 or lower'
            else:
                row = 'twin name only' if q['plan_word'] else 'not planned'
            if q['revealed']:
                col = 'revealed, pick ok' if q['pick_ok'] is True else 'revealed, pick NOT ok'
            elif q['asked']:
                col = 'asked, not revealed'
            elif q['elsewhere']:
                col = 'routed elsewhere'
            elif q['routed_here']:
                col = 'goal asked other property'
            else:
                col = 'goal got no message'
            table[row, col] += 1
        cols = ['goal got no message', 'goal asked other property', 'routed elsewhere', 'asked, not revealed',
                'revealed, pick NOT ok', 'revealed, pick ok']
        heads = ['no message', 'other prop.', 'misrouted', 'asked, no rev.', 'rev., pick NO', 'rev., pick ok']
        rows = ['no plan output', 'not planned', 'twin name only', 'planned #2 or lower', 'planned #1']
        print('   plan status x interview outcome (requirements; "other prop." = the goal got messages, all about '
              'another property):')
        print('     ' + ' ' * 20 + ''.join(f'{h:>15s}' for h in heads))
        for r in rows:
            if any(table[r, c] for c in cols):
                print(f'     {r:20s}' + ''.join(f'{table[r, c]:15d}' for c in cols))

        # messages
        mc, kinds, unused, pacing_or = collections.Counter(), collections.Counter(), 0, 0
        to_marked = 0
        for b in baskets:
            unused += b['limit'] - len(b['messages'])
            for m in b['messages']:
                mc[message_class(m, b)] += 1
                kinds[m['kind']] += 1
                to_marked += bool(b['needs'][m['goal']])
                pacing_or += m['kind'] == 'pacing' and len(m['listed']) <= 1
        sent = sum(len(b['messages']) for b in baskets)
        print(f"   messages: {sent} sent of {sum(b['limit'] for b in baskets)} ({unused} unused); "
              f"routed to goals with hidden needs {to_marked}")
        inside = [b for b in baskets if any(b['needs'][g] for g in b['goals'])]
        sent_in = sum(len(b['messages']) for b in inside)
        to_marked_in = sum(bool(b['needs'][m['goal']]) for b in inside for m in b['messages'])
        skipped = sum(1 for b in inside for g in b['goals'] if b['needs'][g]
                      and not any(m['goal'] == g for m in b['messages']))
        print(f"   in the {len(inside)} baskets holding a hidden need: {sent_in} messages, {to_marked_in} to goals with "
              f"hidden needs, {sent_in - to_marked_in} to goals without; goals with hidden needs left without a "
              f"message: {skipped}")
        misrouted = sum(m['meant'] is not None and m['meant'] != m['goal'] for b in baskets for m in b['messages'])
        unknown = sum(m['meant'] is None for b in baskets for m in b['messages'])
        print(f'   messages routed to another goal than the item they name: {misrouted} (item not identified: {unknown})')
        spread = sum(len({m['goal'] for m in b['messages']}) == len(b['messages']) for b in baskets)
        print(f'   baskets whose messages went to as many distinct goals as messages: {spread} of {len(baskets)}')
        print('   message classes: ' + '; '.join(f'{k}: {n}' for k, n in mc.most_common()))
        print('   reply kinds: ' + '; '.join(f'{k}: {n}' for k, n in kinds.most_common())
              + f'; pacing replies to a one-property question (the item name holds "or" or a comma): {pacing_or}')
        ranks = collections.Counter()
        positions = collections.Counter()
        for b in baskets:
            for m in b['messages']:
                r = m['plan_rank']
                ranks['not a plan pick' if r is None else f"plan #1{' hinted' if r[1] else ''}" if r[0] == 1
                      else f"plan #2+{' hinted' if r[1] else ''}"] += 1
                positions[m['item']] += 1
        print('   messages by the plan rank of the property asked: ' + '; '.join(f'{k}: {n}' for k, n in sorted(ranks.items())))
        print('   messages by the agent item number they were about: ' + '; '.join(f'item {k}: {n}' for k, n in sorted(positions.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))))
        reach = collections.Counter()
        for q in {(q['cell'], q['goal']): q for q in reqs}.values():
            reach[(q['item'], bool(q['routed_here']))] += 1
        print('   goals with hidden needs by item number (messaged / not): ' + '; '.join(
            f"item {n}: {reach[(n, True)]}/{reach[(n, False)]}" for n in sorted({k[0] for k in reach})))
        marked_baskets = [b for b in baskets if any(b['needs'][g] for g in b['goals'])]
        ceiling = sum(min(b['limit'], sum(len(b['needs'][g]) for g in b['goals'])) for b in marked_baskets)
        print(f'   ceiling at one property per message: {ceiling} of {c["requirements"]} requirements')

        # the plan prompt's prior ("most of the read listings carry it, several values"): hidden keys vs asked keys
        def prior(rows):
            return any(2 * k[1] >= k[2] and k[3] >= 2 for k in rows)
        asked_rows = [[k for k in b['keys'].get(b['aisles'][m['goal']], []) if m['listed'] and norm(k[0]) == norm(m['listed'][0])]
                      for b in baskets for m in b['messages'] if b['keys']]
        base = [prior([k]) for b in baskets if b['keys'] for g in b['goals'] for k in b['keys'].get(b['aisles'][g], [])]
        print(f"   prior 'carried by >= half of the read listings, >= 2 values': hidden keys {c['key carried by >= half, >= 2 values']}"
              f" of {c['requirements']}; asked keys {sum(prior(r) for r in asked_rows)} of {len(asked_rows)} "
              f"({sum(not r for r in asked_rows)} asked names are not a listed key); all listed keys {sum(base)} of {len(base)}")

    # cross-version table: the same goal in the same basket across versions
    print('\n' + '=' * 118)
    print('# The same requirement across versions (cell, goal, field): asked / revealed / pick satisfies / goal verdict')
    print('=' * 118)
    index = {(q['cell'], q['basket'], q['goal'], q['field']): {} for v in VERSIONS for q in all_reqs[v]}
    for v in VERSIONS:
        for q in all_reqs[v]:
            index[(q['cell'], q['basket'], q['goal'], q['field'])][v] = q
    for key in sorted(index):
        cell, _, goal, field = key
        row = [f"{v}: {'A' if q['asked'] else '-'}{'R' if q['revealed'] else '-'}"
               f" {'ok ' if q['pick_ok'] else 'NO ' if q['pick_ok'] is False else 'abs'} {q['pick']} {q['category']}"
               for v, q in index[key].items()]
        print(f'{cell} {goal} {field:24s} | ' + ' | '.join(row))
    print('A = asked (routed to the goal, names the property), R = revealed; ok / NO / abs = the ordered listing states '
          'the hidden value / states another value / does not state the field')

    # counterfactual on the replica shopper alone: the agent's own question form naming the hidden property
    print('\n# Counterfactual, replica shopper only (offline, no model): "What <field> would you like for the <item>?" '
          'sent to the goal, at message index 0, 1 and 2')
    print('  (SubjectShopper of the goal with the runs\' shopper seed; the pacing rule counts commas and "or" in the text)')
    seen = set()
    for q in all_reqs['v5']:
        key = (q['goal'], q['field'], q['item_name'])
        if key in seen:
            continue
        seen.add(key)
        shopper = RW.SubjectShopper(TASKS[q['goal']], STORE.shopper_model)
        text = f"What {q['field']} would you like for the {q['item_name']}?"
        need = next(n for n in TASKS[q['goal']]['hidden_needs'] if n['field'] == q['field'])
        outs = []
        for index in range(3):
            if RW.named_count(text) > 1:
                outs.append('pacing')
                continue
            reply, how = shopper.reply(text, index)
            outs.append(f"{how}{'+REVEAL' if RB._reveal_text(reply, need) else ''}")
        print(f'   {q["goal"]} {q["field"]:24s} "{text}" -> ' + ', '.join(outs))

    # goals with hidden needs: pass rates (K4-K5 here; all baskets for Kevin's 8/26 statement)
    print('\n# Goals carrying hidden needs vs other goals, K4-K5 (Kevin\'s 8/26 vs 72/76 is over all v5 baskets K2-K5)')
    for v in VERSIONS:
        marked = collections.Counter()
        for b in all_baskets[v]:
            for g in b['goals']:
                key = 'marked' if b['needs'][g] else 'other'
                marked[key] += 1
                marked[key + '_ok'] += b['categories'].get(g) == 'correct'
        print(f"   {v}: goals with hidden needs correct {marked['marked_ok']}/{marked['marked']}; "
              f"other goals {marked['other_ok']}/{marked['other']}; complete baskets "
              f"{sum(b['complete'] for b in all_baskets[v])}/{len(all_baskets[v])}")


if __name__ == '__main__':
    main()
