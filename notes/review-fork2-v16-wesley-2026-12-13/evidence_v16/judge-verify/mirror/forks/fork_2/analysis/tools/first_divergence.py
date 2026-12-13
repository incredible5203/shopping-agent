"""Two agents' runs of the same race tasks, step by step, to find the first decision where they part.

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed. Request texts are not public, so the trace shows what each agent did and what it was told.

For every task named (or every task where the two agents' outcomes differ on the validator given), each run is printed
as a condensed timeline:
- **search:** consecutive searches with the same query are one line (with the number of pages);
- **view:** listings looked at, by id;
- **message:** the agent's message and the shopper's reply, with the reply's class (requirement, pacing, confused,
  no preference, other);
- **cart:** each cart change and cart view, as (listing, count) lines;
- **end:** the purchase or decline call, and the episode's termination and failure label.

Usage: python3 -I first_divergence.py RAW_DIR AGENT_A AGENT_B [--validator PREFIX] [--tasks T ...] [--width N]
"""
import argparse
import collections
import glob
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import failure_mechanisms as F  # noqa: E402
import race_order_probe as O  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
NOPREF = re.compile(r"leave that open|zero opinion|no bother which|haven't really thought|not fussed|no particular wish|"
                    r"neither here nor there|leave it open|pick freely|whatever|no opinion|anything goes|don't mind|"
                    r"no preference|pick whichever|no strong|i'm easy|up to you|your call|surprise me|anything works|"
                    r"could take it or leave it|any will do|not bothered|all the same to me", re.I)


def reply_class(text):
    kind = O.reply_kind(text)
    if kind != 'other':
        return kind
    if F.PACING.search(text):
        return 'pacing'
    if F.CONFUSED.search(text):
        return 'confused'
    if NOPREF.search(text) or F.NOPREF.search(text):
        return 'no preference'
    return kind


def cart_rows(obs):
    """(listing, count) rows of a cart view whose lines are a list of dicts."""
    for value in obs.values() if isinstance(obs, dict) else []:
        if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
            rows = []
            for row in value:
                ids = [y for y in row.values() if isinstance(y, str) and PID.fullmatch(y)]
                counts = [y for k, y in row.items() if isinstance(y, int) and not isinstance(y, bool) and O.COUNT.search(k) and not O.NOT_COUNT.search(k) and not re.search(r'charge|amount|fee', k, re.I)]
                if len(ids) == 1:
                    rows.append((ids[0], counts[0] if counts else None))
            if rows:
                return rows
    return None


def runs(raw, names):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    out = collections.defaultdict(list)
    for agent in selection:
        if agent['agent_name'] not in names:
            continue
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                body = json.load(gzip.open(paths[0]))['body'] if paths else None
                out[(agent['agent_name'], item['item_id'])].append((item, body))
    return out


def timeline(body, width):
    lines, last_query = [], None
    for step in body.get('interaction') or []:
        for call in step.get('calls') or []:
            name, args, obs = str(call.get('tool_name')), call.get('args') or {}, call.get('observation')
            text_args = json.dumps(args, ensure_ascii=False)
            text_obs = json.dumps(obs, ensure_ascii=False)
            if step.get('message') is not None or step.get('shopper_message') is not None:
                reply = str(step.get('shopper_message') or '')
                lines.append(f"  MSG  {str(step.get('message'))[:width]}")
                lines.append(f"       -> [{reply_class(reply)}] {reply[:width]}")
                last_query = None
                continue
            query = next((v for k, v in args.items() if isinstance(v, str) and not PID.fullmatch(v) and not re.search(r'token|after|cursor|page|way|mode', k, re.I)), None)
            ids = PID.findall(text_args)
            cart = O.M.cart_lines(obs) if isinstance(obs, dict) else None
            if cart is None and re.search(r'bag|cart|basket|trolley', name + text_obs[:200], re.I):
                cart = cart_rows(obs)
            if cart is not None:
                lines.append(f"  CART {name}: {sorted(cart)} total={O.cart_total(obs)}")
                last_query = None
            elif O.whole_selection(args) is not None:
                lines.append(f"  SET  {name}: {O.whole_selection(args)} -> {text_obs[:60]}")
                last_query = None
            elif O.line_update(obs):
                lines.append(f"  LINE {name}: {O.line_update(obs)} -> {text_obs[:60]}")
                last_query = None
            elif query and not ids:
                if query == last_query and lines:
                    lines[-1] = re.sub(r'\(pages (\d+)\)$', lambda m: f'(pages {int(m.group(1)) + 1})', lines[-1])
                else:
                    tally = re.search(r'"result_tally": (\d+)|"total[a-z_]*": (\d+)', text_obs)
                    lines.append(f"  FIND {name}: {query[:80]!r} hits={tally and (tally.group(1) or tally.group(2))} (pages 1)")
                    last_query = query
            elif ids:
                lines.append(f"  LOOK {name}: {' '.join(sorted(set(ids)))[:width]}")
                last_query = None
            else:
                lines.append(f"  CALL {name}: {text_args[:60]} -> {text_obs[:width]}")
                last_query = None
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('a')
    ap.add_argument('b')
    ap.add_argument('--validator', default='')
    ap.add_argument('--tasks', nargs='*', default=[])
    ap.add_argument('--width', type=int, default=200)
    args = ap.parse_args()
    data = runs(args.raw, {args.a, args.b})
    tasks = sorted({t for _, t in data})
    chosen = []
    for task in tasks:
        if args.tasks and task not in args.tasks:
            continue
        pick = {}
        for name in (args.a, args.b):
            pick[name] = [(i, b) for i, b in data.get((name, task), []) if i['validator_hotkey'].startswith(args.validator)]
        if not args.tasks:
            outcome = {n: tuple(i['verdict_status'] for i, _ in pick[n]) for n in pick}
            if outcome[args.a] == outcome[args.b]:
                continue
        chosen.append((task, pick))
    for task, pick in chosen:
        print('=' * 100)
        print(task)
        for name in (args.a, args.b):
            for item, body in pick[name]:
                head = f"-- {name} [{item['validator_hotkey'][:8]}] {item['verdict_status']}"
                if body is None:
                    print(head, '(no feedback)')
                    continue
                print(head, f"label={body.get('failure_category')} end={body.get('termination_code')} steps={body.get('step_count')} "
                      f"issues={body.get('observable_issues')}")
                print('\n'.join(timeline(body, args.width)))
    print(f'\n{len(chosen)} tasks')


if __name__ == '__main__':
    main()
