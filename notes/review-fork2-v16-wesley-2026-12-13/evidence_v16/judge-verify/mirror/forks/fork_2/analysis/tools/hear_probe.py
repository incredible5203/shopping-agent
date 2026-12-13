"""Does the agent's reply reader keep the reply's framing words in a heard value? (agent_v2 plan, D, the ending stage)

Race 50 lost one train episode (t-7ba534058f) because the reply "... so I need style showing moccasin." was read as
"style: showing moccasin": the agent searched for "showing moccasin", passed over the listings whose record says
"style=moccasin", and ended without a purchase. This probe measures whether that reading is systematic.

It takes the firm replies (a stated preference) that shoppers sent in the harvested race feedback, with the question
each one answered, and gives them to the agent's own `hear` call (its HEAR prompt, models and checks) through the paid
runner's RealProxy. The reader's value is then compared with the reply: a value that keeps a framing word the reply
put before the value ("showing", "matching", "of the ...", "in terms of", ...) is counted as a framing leak.

Paid probe. The race feedback is public data harvested by notes/qualifying-replica/collect.py (kept outside the
repository); nothing downloaded is executed.

**Plain mode** (`--plain N`) asks the reverse question: does the reader invent a requirement from a reply that names
no asked property? Such replies come from a handful of fixed sentences per race: no-preference replies ("I'm happy with
whichever you land on, just as long as it's quick."), confused replies and pacing replies. Every distinct sentence sent
at least N times in a race is read once with one real question it answered, and any requirement the reader returns is
an invented one.

Usage: python3 -I hear_probe.py --agent PATH --raw RAW_DIR [--raw RAW_DIR ...] --key-file KEY --out DIR
       [--per-frame 6] [--plain N [--match REGEX]] [--runs 1] [--limit-usd 0.3] [--dry]
"""
import argparse
import collections
import glob
import gzip
import json
import random
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'notes' / 'submissions' / 'r18-paid-eval-2026-12-08'))
import paid_eval as pe  # noqa: E402

sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
from fork_eval import SOURCE_MODELS  # noqa: E402
pe.r16.APPROVED.update(SOURCE_MODELS)

LIB = runpy.run_path(str(ROOT / 'forks' / 'fork_2' / 'checks' / 'finish.py'), run_name='lib')

FIRM = re.compile(r"\bneed\b|\bonly\b|firm|made up my mind|won't|will not|settled|nothing but|full stop|suit me|"
                  r"not budging|not be shifted|set on|insist|has to be|must be|stays", re.I)
FRAMES = ['showing', 'matching', 'featuring', 'marked', 'being', 'in terms of', 'regarding', 'of the', 'equal to',
          'set to', 'with', 'as']
PLAIN = re.compile(r"whatever|don't mind|do not mind|any of them|pick freely|no (?:particular )?(?:wish|view|say|preference)|"
                   r"leave it open|not fussed|not picky|happy with any|up to you|your call|carry on", re.I)
QUESTION = re.compile(r'(?:what|which) (.+?) would you like for (?:the |your )?(.+?)\?', re.I)


def frame_of(answer):
    """The framing word that stands right before the value in a firm reply, or '' when none is seen."""
    low = answer.lower()
    for frame in FRAMES:
        if re.search(r'\b' + re.escape(frame) + r'\b', low):
            return frame
    return ''


def collect(raws):
    pairs = []
    for raw in raws:
        selection = json.load(open(raw + '/race-selection.json'))['agents']
        for agent in selection:
            doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
            for group in (doc.get('body') or {}).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    eid = item.get('episode_result_id')
                    paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                    if not paths:
                        continue
                    body = json.load(gzip.open(paths[0]))['body']
                    for step in body.get('interaction') or []:
                        answer = step.get('shopper_message') or ''
                        if not answer or not FIRM.search(answer) or PLAIN.search(answer):
                            continue
                        for call in step.get('calls') or []:
                            text = ' '.join(str(v) for v in (call.get('args') or {}).values() if isinstance(v, str))
                            match = QUESTION.search(text)
                            props = [p.strip() for p in re.split(r',|\bor\b', match.group(1)) if p.strip()] if match else []
                            if match and any(re.search(r'\b' + re.escape(p.lower()) + r'\b', answer.lower()) for p in props):
                                pairs.append({'race': Path(raw).parent.name, 'question': text.strip(), 'answer': answer,
                                              'props': [p.strip() for p in re.split(r',|\bor\b', match.group(1)) if p.strip()],
                                              'item': match.group(2).strip()})
    return pairs


def collect_plain(raws, least):
    """Distinct replies naming none of the asked properties, sent at least `least` times in a race, each with one
    question it answered."""
    out = []
    for raw in raws:
        texts, example = collections.Counter(), {}
        selection = json.load(open(raw + '/race-selection.json'))['agents']
        for agent in selection:
            doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
            for group in (doc.get('body') or {}).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    eid = item.get('episode_result_id')
                    paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                    if not paths:
                        continue
                    for step in json.load(gzip.open(paths[0]))['body'].get('interaction') or []:
                        answer = step.get('shopper_message') or ''
                        for call in step.get('calls') or [] if answer else []:
                            text = ' '.join(str(v) for v in (call.get('args') or {}).values() if isinstance(v, str))
                            match = QUESTION.search(text)
                            if not match:
                                continue
                            props = [p.strip() for p in re.split(r',|\bor\b', match.group(1)) if p.strip()]
                            if any(re.search(r'\b' + re.escape(p.lower()) + r'\b', answer.lower()) for p in props):
                                continue
                            texts[answer] += 1
                            example.setdefault(answer, {'race': Path(raw).parent.name, 'question': text.strip(), 'answer': answer,
                                                        'props': props, 'item': match.group(2).strip()})
        out += [dict(example[a], sent=n) for a, n in texts.most_common() if n >= least]
    return out


def leak(value, answer):
    """The framing words the reader kept in the value."""
    low = value.lower()
    return [f for f in ('showing', 'matching', 'featuring', 'marked', 'being', 'in terms of', 'regarding', 'need',
                        'only', 'of the') if re.search(r'\b' + re.escape(f) + r'\b', low) and
            not re.search(r'\b' + re.escape(f) + r'\b', ' '.join(re.findall(r'\w+', value.split(':')[0].lower())))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--agent', required=True)
    ap.add_argument('--raw', required=True, action='append')
    ap.add_argument('--key-file', required=True)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--per-frame', type=int, default=6)
    ap.add_argument('--limit-usd', type=float, default=0.3)
    ap.add_argument('--seed', type=int, default=50)
    ap.add_argument('--plain', type=int, default=0, help='Read every reply naming no asked property sent at least this often.')
    ap.add_argument('--runs', type=int, default=1)
    ap.add_argument('--match', default='', help='In plain mode, only replies matching this regular expression.')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    if args.plain:
        return plain(args)
    pairs = collect(args.raw)
    distinct = {}
    for p in pairs:
        distinct.setdefault((p['answer'], p['question']), p)
    by_frame = collections.defaultdict(list)
    for p in distinct.values():
        by_frame[(p['race'], frame_of(p['answer']))].append(p)
    rng = random.Random(args.seed)
    chosen = []
    for key in sorted(by_frame):
        group = by_frame[key]
        rng.shuffle(group)
        chosen += group[:args.per_frame]
    print('firm replies', len(pairs), 'distinct', len(distinct), 'probed', len(chosen),
          {f'{r}/{f or "none"}': len(v) for (r, f), v in sorted(by_frame.items())}, flush=True)
    key = open(args.key_file).read().strip()
    budget = pe.Budget(args.limit_usd, 60)
    m, _client = LIB['load'](args.agent)
    tally = collections.Counter()
    for n, p in enumerate(chosen):
        proxy = pe.RealProxy(None, key=key, budget=budget, log=args.out / 'calls.jsonl', episode=f'hear#{n}', dry=args.dry)
        m.ProxyClient = lambda **kwargs: proxy
        m._llm = proxy
        if isinstance(getattr(m, '_llm_short', None), dict):
            m._llm_short.clear()
        ep = m.Loom({'environment': {'policy_view': {'query': f"I want {p['item']}.", 'tools': [], 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = False  # as in a race: a doubtful reading may be read again
        ep.items = [m.Item(p['item'], '', 1, [])]
        ep.budget = None
        error = None
        try:
            heard = ep.hear([(1, p['question'], p['answer'])], sizes=[len(p['props'])])
        except Exception as exc:
            heard, error = {}, f'{type(exc).__name__}: {exc}'[:200]
        needs = [str(e.get('need')) for e in (heard.get('needs') or []) if isinstance(e, dict)]
        leaks = sorted({w for v in needs for w in leak(v, p['answer'])})
        frame = frame_of(p['answer'])
        tally[(p['race'], frame or 'none', 'leak' if leaks else ('heard' if needs else 'nothing heard'))] += 1
        row = {**p, 'frame': frame, 'needs': needs, 'leaks': leaks, 'error': error, 'cost': round(proxy.episode_cost, 5),
               'trace': [e for e in ep.trace if e.get('kind', '').startswith('heard')]}
        with open(args.out / 'results.jsonl', 'a') as handle:
            handle.write(json.dumps(row, default=str) + '\n')
        print(json.dumps({k: row[k] for k in ('race', 'frame', 'answer', 'needs', 'leaks', 'error')}), flush=True)
    print('\nrace, frame, reading: count')
    for k, v in sorted(tally.items()):
        print(f'  {" | ".join(k)}: {v}')
    print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)


def plain(args):
    chosen = [p for p in collect_plain(args.raw, args.plain) if not args.match or re.search(args.match, p['answer'], re.I)]
    print('plain replies probed', len(chosen), flush=True)
    key = open(args.key_file).read().strip()
    budget = pe.Budget(args.limit_usd, 60)
    m, _client = LIB['load'](args.agent)
    invented = 0
    for n, p in enumerate(chosen):
        for run in range(args.runs):
            proxy = pe.RealProxy(None, key=key, budget=budget, log=args.out / 'calls.jsonl', episode=f'plain#{n}#{run}', dry=args.dry)
            m.ProxyClient = lambda **kwargs: proxy
            m._llm = proxy
            if isinstance(getattr(m, '_llm_short', None), dict):
                m._llm_short.clear()
            ep = m.Loom({'environment': {'policy_view': {'query': f"I want {p['item']}.", 'tools': [], 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = False
            ep.items = [m.Item(p['item'], '', 1, [])]
            ep.budget = None
            ep.hear_reads = 0
            error = None
            try:
                heard = ep.hear([(1, p['question'], p['answer'])], sizes=[len(p['props'])])
            except Exception as exc:
                heard, error = {}, f'{type(exc).__name__}: {exc}'[:200]
            needs = [str(e.get('need')) for e in (heard.get('needs') or []) if isinstance(e, dict)]
            invented += bool(needs)
            row = {**p, 'run': run, 'needs': needs, 'crowded': heard.get('crowded'), 'free': heard.get('free'), 'error': error,
                   'cost': round(proxy.episode_cost, 5)}
            with open(args.out / 'results.jsonl', 'a') as handle:
                handle.write(json.dumps(row, default=str) + '\n')
            print(json.dumps({k: row[k] for k in ('race', 'sent', 'answer', 'needs', 'crowded', 'error')}), flush=True)
    print(f'\nreadings with an invented requirement: {invented} of {len(chosen) * args.runs}')
    print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)


if __name__ == '__main__':
    main()
