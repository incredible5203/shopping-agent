"""Mechanism-faithful offline check: how many held-back properties ("points") the agent's questions draw out (RC1).

Root cause (analysis/phase0-race-process-2026-12-11.md, sections 3 and 7b): the race checks that every point was
asked. The shopper classifies each message to one subject, the first listed subject it asks about. A point gets its
reveal reply; a decoy or no listed subject gets a no-preference reply. Race shoppers also refuse stacked questions
with a pacing reply, and some messages draw a confused reply.

What runs, per task of analysis/tools/known_points.py (13 requests, 16 points):
- **The agent's own code** for the interview: question choice, order, width and wording. Its model calls are
  replaced:
  - the request reading (`brief`) and the question plan (`plan`) by the outputs recorded for that agent version
    (analysis/tools/planner_probe.py, results.jsonl);
  - the reply reading (`hear`) by a reader that follows the JSON contract of the agent's own prompt: a reveal goes to
    "needs", a pacing reply to "crowded", a confused reply to "unclear" only when the contract has that field, and a
    no-preference reply to "free".
- **A shopper in two forms.**
  - **Without noise, the mechanism:** a message counts for one subject, the first listed one it asks about (points
    and decoys, with the points' aliases). A point gets its reveal reply; a decoy or no listed subject gets a
    no-preference reply.
  - **With noise, calibrated to a race.** A stacked question is refused with a pacing reply at that race's rate.
    Otherwise a point the message asks is revealed with that race's measured rate for its position: alone, first of
    several, later after other properties, or after another held-back property. Two calibrations are run, race 49
    (pacing refusals) and race 50 (none). The rates count a reveal as a reply that names the asked property and is
    not a no-preference, confused or pacing reply. An earlier calibration used a phrase list that missed race 50's
    dialect and undercounted reveals in stacked questions; it was replaced on December 11.

Each task runs over 40 fixed seeds, and once with pacing and confusion off. The check reports the share of points
revealed, and passes when nothing raises an error and no run sends more messages than the limit. The comparison
between versions is the result; the pass mark is set when v2's candidate is compared with v1.

Usage: python3 -I checks/race_shopper.py AGENT_PATH RESULTS_JSONL PRACTICE_PACK [--seeds 40] [--tasks ...]
"""
import argparse
import collections
import json
import random
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
LIB = runpy.run_path(str(HERE.with_name('finish.py')), run_name='lib')
sys.path.insert(0, str(HERE.parents[1] / 'analysis' / 'tools'))
import known_points as KP  # noqa: E402

CALIBRATIONS = {
    # Measured with a reveal defined as a reply that names the asked property and is not a no-preference, confused or
    # pacing reply. Rates for stacked questions are given among the questions not refused with a pacing reply.
    'race49': {'alone': 0.96, 'first of several': 0.74, 'later, after other properties': 0.59, 'after another held-back property': 0.10, 'pacing': 0.24},
    'race50': {'alone': 0.76, 'first of several': 0.78, 'later, after other properties': 0.45, 'after another held-back property': 0.10, 'pacing': 0.0},
}
PACING_REPLY = 'Could we take it in single deliveries, with one question and then a pause for my answer?'


def norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).strip()


def asked_properties(text):
    match = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', text.split('?')[0].lower())
    return [norm(p) for p in re.split(r',| or ', match.group(1)) if p.strip()] if match else []


def same(prop, subject):
    a, b = norm(prop), norm(subject)
    return bool(a) and bool(b) and (a == b or a in b.split() or b in a or a in b)


class Shopper:
    """Without noise: one subject per message, the first listed one. With noise: calibrated to race 49 (see REVEAL)."""

    def __init__(self, task, rng, noisy, rates=None):
        self.task, self.rng, self.noisy, self.rates = task, rng, noisy, rates
        self.revealed = set()

    def point_of(self, prop):
        return next((p for p in self.task['points'] if any(same(prop, a) for a in p['aliases'])), None)

    def reply(self, text):
        props = asked_properties(text) or [norm(text)]
        if not self.noisy:
            for prop in props:
                point = self.point_of(prop)
                if point:
                    self.revealed.add(point['name'])
                    return point['reveals'][0]
                if any(same(prop, decoy) for decoy in self.task['decoys']):
                    break
            return self.task['open_replies'][0]
        if len(props) >= 2 and self.rng.random() < self.rates['pacing']:
            return PACING_REPLY
        seen_point = False
        for k, prop in enumerate(props):
            point = self.point_of(prop)
            if not point:
                continue
            if len(props) == 1:
                chance = self.rates['alone']
            elif seen_point:
                chance = self.rates['after another held-back property']
            else:
                chance = self.rates['first of several'] if k == 0 else self.rates['later, after other properties']
            seen_point = True
            if point['name'] not in self.revealed and self.rng.random() < chance:
                self.revealed.add(point['name'])
                return point['reveals'][0]
        return self.task['open_replies'][0]


def reader(task):
    def read(prompt):
        unclear_field = '"unclear"' in prompt
        body = prompt.split('QUESTIONS AND ANSWERS:', 1)[-1]
        out = {'needs': [], 'crowded': [], 'free': []}
        if unclear_field:
            out['unclear'] = []
        for number, head, question, answer in re.findall(r'(\d+)\. \(([^)]*)\) Q: (.*?)\nA: (.*?)(?=\n\d+\. \(|\Z)', body, re.S):
            number, answer = int(number), answer.strip()
            item = int(re.search(r'item (\d+)', head).group(1)) if re.search(r'item (\d+)', head) else 1
            if answer == PACING_REPLY:
                out['crowded'].append(number)
            elif answer in task['confused_replies']:
                if unclear_field:
                    out['unclear'].append(number)
            else:
                point = next((p for p in task['points'] if answer in p['reveals']), None)
                if point:
                    out['needs'].append({'item': item, 'need': f"{point['name']}: as stated", 'points': False})
                else:
                    out['free'] += [{'item': item, 'property': p} for p in asked_properties(question)]
        return out
    return read


def run_one(m, material, recorded, task_id, seed, noisy, listings, rates=None):
    task = material.task(task_id, listings)
    tools = material.tools()
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in task['rows']})
    ep = m.Loom({'environment': {'policy_view': {'query': task['request'], 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    read = reader(task)

    def ask(kind, prompt, models=None, max_tokens=None, started=None):
        if kind in ('brief', 'brief.late', 'plan'):
            got = recorded.get(kind)
            return json.loads(json.dumps(got)) if got is not None else None
        if kind == 'hear':
            return read(prompt)
        return None
    ep.ask = ask
    ep.read_request()
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': task['rows']})
    for record in task['records']:
        ep.absorb(dict(record))
    shopper = Shopper(task, random.Random(seed), noisy, rates)
    sent = []

    def send(questions, floor=6):
        out = []
        for number, label, text in questions:
            answer = shopper.reply(text)
            sent.append((text, answer))
            out.append((number, text, answer))
        ep.msg_used += len(out)
        return out
    ep.send = send
    ep.msg_limit = int(ep.brief.get('messages') or 3) if isinstance(ep.brief.get('messages'), int) else 3
    ep.msg_used = 0
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    return {'revealed': len(shopper.revealed), 'points': len(task['points']), 'sent': sent, 'limit': ep.msg_limit,
            'over': len(sent) > ep.msg_limit, 'error': error}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('agent')
    ap.add_argument('results', type=Path, help='planner_probe.py results.jsonl recorded for this agent version')
    ap.add_argument('pack', type=Path)
    ap.add_argument('--seeds', type=int, default=40)
    ap.add_argument('--tasks', nargs='*')
    ap.add_argument('--listings', type=int, default=8)
    args = ap.parse_args()
    m, _client = LIB['load'](args.agent)
    material = KP.Material(args.pack)
    recordings = collections.defaultdict(list)
    for line in open(args.results):
        r = json.loads(line)
        recordings[r['task']].append(r['recorded'])
    totals = collections.Counter()
    bad = []
    for task_id in args.tasks or (KP.PRACTICE_POINT_TASKS + KP.QUALIFYING_POINT_TASKS):
        for k, recorded in enumerate(recordings.get(task_id, [])):
            quiet = run_one(m, material, recorded, task_id, 0, False, args.listings)
            line = f"{task_id} recording {k + 1}: points {quiet['points']}, revealed without noise {quiet['revealed']}"
            totals['points'] += quiet['points']
            totals['quiet'] += quiet['revealed']
            for name, rates in CALIBRATIONS.items():
                noisy = [run_one(m, material, recorded, task_id, seed, True, args.listings, rates) for seed in range(args.seeds)]
                mean = sum(r['revealed'] for r in noisy) / len(noisy)
                totals[name] += mean
                line += f', calibrated to {name} {mean:.2f}'
                bad += [(task_id, r['error'], r['over']) for r in noisy if r['error'] or r['over']]
            if quiet['error'] or quiet['over']:
                bad.append((task_id, quiet['error'], quiet['over']))
            print(line)
            for text, answer in quiet['sent']:
                print(f'      Q: {text[:100]}\n      A: {answer[:80]}')
    print(f"\npoints {totals['points']}: revealed without noise {totals['quiet']} ({totals['quiet'] / max(totals['points'], 1):.0%})"
          + ''.join(f", {name} {totals[name]:.1f} ({totals[name] / max(totals['points'], 1):.0%})" for name in CALIBRATIONS))
    print('errors or messages over the limit:', len(bad), bad[:3])
    print('passed' if not bad else 'FAILED')


if __name__ == '__main__':
    main()
