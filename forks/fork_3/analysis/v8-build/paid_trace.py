"""Trace recorded fork_3 v8 episodes offline from private/oro.

python3 -I -B forks/fork_3/analysis/v8-build/paid_trace.py ROOT PHASE BUILD SHA256 [--json PATH] [--diagnose-capped]

Verify v8 on its own recordings before trying frozen v7 B on those same
recordings. A different or additional request stops that pairing immediately.
The historical B comparison uses separate recordings and is descriptive.
An exit of 0 verifies the replay, 1 means incomplete pairing or capped evidence, 2 means invalid
evidence. This diagnostic never runs an evaluation or authorizes a phase.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regression_inputs import CELLS, FORK, HERE, HISTORY, PLAY, ROOT, cell_dir, cell_hash, digest, read, save
from regression_replay import player

V8 = 'cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8'
B = HISTORY[7][2]
PHASES = {'kl': ('KL2', 'KL3'), 'j5': ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')}


def instrument(module):
    """Observe return values without invoking extra diagnostics."""
    log = dict(decisions=[], demand=[])

    def wrap(name):
        original = getattr(module.Cairn, name)

        def observed(agent, *a, **kw):
            step = agent.step
            answer = original(agent, *a, **kw)
            if name == 'order_check':
                if any(answer):
                    log['demand'].append(dict(step=step, caller=sys._getframe(1).f_code.co_name,
                                              issues=answer[0], fixes=answer[1]))
            else:
                value = [a[0] if a else kw.get('stage'), answer[0]] if name == 'gate' else answer
                log['decisions'].append(dict(step=step, method=name, result=copy.deepcopy(value)))
            return answer

        setattr(module.Cairn, name, observed)

    for name in ['gate', 'buy_faults', 'line_faults', 'count_fixes', 'fill_short_cart', 'order_check']:
        if hasattr(module.Cairn, name):
            wrap(name)
    return log


EVALUATOR = Path('notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py')
LOCAL_FAILURE = dict(kind='network', status=None, body='no response (network error or timeout)')


class CappedAttempt:
    """Map a local refusal to the player's identical network-result branch.

    The raw request stays intact. No response, cost or transport-error record
    is added. A local admission failure consumes zero simulated seconds.
    """
    def __init__(self, raw):
        assert raw['capped'] is True
        self.raw = raw

    def __getitem__(self, key):
        if key == 'request':
            return self.raw[key]
        if key == 'elapsed':
            return 0
        raise KeyError(key)

    def get(self, key):
        assert key == 'transport_error'
        return self.raw['capped']


def play(p, logs, arm, rec, w, episode, native):
    trace = logs[arm]
    for sequence in trace.values():
        sequence.clear()
    task = episode['task']
    attempts = [CappedAttempt(r) if r.get('capped') else r for r in rec]
    out = p['play'](arm, attempts, w, task)
    out.update(copy.deepcopy(trace))
    world = p['world']
    out['passed'] = None
    if not out['stop'] and len(out['sent']) != len(rec):
        out['stop'] = 'ended before consuming all requests'
    if not out['stop']:
        assert len(out['orders']) + len(out['declines']) == 1 and not world.harness_errors, task
        out['passed'] = (world.basket_verdict()['complete'] if '+' in task else p['rw'].judge(world).correct)
    if native:
        assert not out['stop'] and out['matched_store'], (arm, task, out['stop'])
        assert len(out['sent']) == len(rec), task
        assert sum(not r.get('capped') for r in rec) == episode['inference_calls'], task
        assert out['passed'] == episode['verdict']['correct'] and out['parts'] == p['expected'](episode), task
        assert all(out[k] == w[k] == episode[k] for k in ('orders', 'declines')), task
        assert world.canonical_calls == w['canonical_calls'] and world.canonical_observations == w['canonical_observations'], task
    return out


def first(a, b, show=lambda x: x):
    index = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    if index == len(a) == len(b):
        return None
    return dict(index=index + 1, common=index, v8=show(a[index]) if index < len(a) else None,
                b=show(b[index]) if index < len(b) else None)


def describe(obj):
    raw = json.dumps(obj, sort_keys=True).encode()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def content(rec):
    if rec.get('capped'):
        return dict(capped=True)
    reply = rec.get('response') or {}
    if not isinstance(reply, dict) or not reply.get('choices'):
        return dict(status=rec['status'])
    outputs = []
    for choice in reply['choices']:
        message = choice.get('message') or {}
        outputs.append(dict(content=message.get('content'),
                            tools=[tool.get('function') for tool in message.get('tool_calls') or []]))
    return outputs


def compare(v, b):
    return dict(first_store=first(v['calls'], b['calls']),
                first_decision=first(v['decisions'], b['decisions']))


def ending(out):
    return {k: out.get(k) for k in ('passed', 'orders', 'declines', 'parts', 'decisions', 'demand')}


def read_cell(p, folder, cell, build, sha, diagnose=False):
    info = read(folder / 'summary.json')
    assert not info['dry'] and (diagnose or not info['refused_by_limit']), folder
    assert info['build'] == build and info['artifacts']['X0'][1] == sha, folder
    assert digest(folder / 'artifacts' / f'X0-{sha[:8]}.py') == sha
    records = {}
    for line in (folder / 'calls.jsonl').read_text().splitlines():
        r = json.loads(line)
        records.setdefault(r['episode'].split(':', 1)[1], []).append(r)
    episodes = [json.loads(line) for line in (folder / 'episodes.jsonl').read_text().splitlines()]
    assert len(episodes) == CELLS[cell] == len(records) == info['slots']['X0']['episodes']
    assert sum(map(len, records.values())) == info['calls'] + info['refused_by_limit']
    refused = 0
    assert {e['task'] for e in episodes} == set(records)
    for e in episodes:
        assert not e['error'] and not e['hung'] and e['episode'] == 'X0:' + e['task'] and e['slot'] == 'X0'
        admitted = 0
        for r in records[e['task']]:
            assert r['episode'] == e['episode'] and r['request']['model'] == r['model']
            if 'capped' in r:
                assert diagnose and r['capped'] is True and admitted < info['per_episode_calls']
                assert set(r) == {'episode', 'call', 'model', 'request', 'system_head', 'capped'}
                refused += 1
            else:
                assert r.get('status') == 200 and isinstance(r.get('response'), dict) and 'transport_error' not in r
                admitted += 1
            assert r['call'] == admitted
        assert admitted == e['inference_calls']
    assert refused == info['refused_by_limit']
    return {e['task']: e for e in episodes}, records


def trace_cell(p, logs, cell, folder, build, sha, diagnose=False):
    baseline = cell_dir(7, cell)
    original_hash = cell_hash(baseline)
    assert original_hash == read(HERE / 'regression/inputs.json')['cells'][f'7/{cell}']
    fingerprint = cell_hash(folder)
    old, old_rec = read_cell(p, baseline, cell, HISTORY[7][1], B)
    episodes, records = read_cell(p, folder, cell, build, sha, diagnose)
    assert episodes.keys() == old.keys()
    rows = []
    for task, e in episodes.items():
        relative = f'worlds/X0-{task}.json'
        w, previous = read(folder / relative), read(baseline / relative)
        assert w['variants'] == previous['variants'] and w['task'] == previous['task'] == task
        rec = records[task]
        v = play(p, logs, 'cand', rec, w, e, True)
        b = play(p, logs, 'native', rec, w, e, False)
        lost = old[task]['verdict']['correct'] and not v['passed']
        diff = compare(v, b)
        same = not b['stop'] and all(v[k] == b[k] for k in ('calls', 'orders', 'declines', 'parts', 'passed'))
        row = dict(task=task, original_b=old[task]['verdict']['correct'], v8=v['passed'], lost=lost,
                   requests=len(rec), matched_requests=len(b['sent']), b_on_v8=b['passed'], stop=b['stop'],
                   same_outcome_and_store=same, first_decision=diff['first_decision'])
        caps = [dict(attempt=i, admitted_before=r['call'], model=r['model'], request=describe(r['request']))
                for i, r in enumerate(rec, 1) if r.get('capped')]
        row.update(attempts=len(rec), admitted=e['inference_calls'], refused=caps,
                   matched_admitted=sum(not r.get('capped') for r in rec[:len(b['sent'])]))
        if lost or not same or caps:
            row.update(v8_end=ending(v), b_on_v8_end=None if b['stop'] else ending(b),
                       first_store=diff['first_store'], b_on_v8_decisions=b['decisions'] if b['stop'] else None)
        if lost:
            # Fresh outputs differ across runs. Reproduce the historical B order
            # separately and never feed its reply to either agent on v8's run.
            prior = old_rec[task]
            orig = play(p, logs, 'native', prior, previous, old[task], True)
            hist = compare(v, orig)
            hist.update(b_end=ending(orig), requests=len(prior),
                        first_request=first([r['request'] for r in rec], [r['request'] for r in prior], describe),
                        first_reply=first(list(map(content, rec)), list(map(content, prior)), describe))
            row['historical'] = hist
            print(cell, task, 'lost', 'same-recording B', b['passed'], 'store', hist['first_store'],
                  'decision', hist['first_decision'], file=sys.stderr, flush=True)
        rows.append(row)
    assert cell_hash(folder) == fingerprint
    return dict(cell=cell, input_sha256=fingerprint, baseline_sha256=original_hash, episodes=rows)


def main(args):
    assert Path.cwd() == ROOT and args.sha == V8 and digest(FORK / 'agent.py') == V8
    plan = read(args.root / 'plan.json')
    assert plan['build'] == args.build and plan['sha256'] == V8 and plan['versions']['baseline'] == B and plan['seed'] == 0
    if args.diagnose_capped:
        assert digest(EVALUATOR) == plan['harnesses'][str(EVALUATOR)]
        assert 'return None, ' + repr(LOCAL_FAILURE).replace("'", '"') in EVALUATOR.read_text().split('if not allowed:', 1)[1].split('body = transform', 1)[0]
        assert 'return proxy.Result(None, ' + repr(LOCAL_FAILURE) + ')' in PLAY.read_text().split("if row.get('transport_error'):", 1)[1].split('if str(row', 1)[0]
    p = player(FORK / 'agent.py', V8, 7)
    logs = {k: instrument(p['agents'][k]) for k in ('cand', 'native')}
    cells = []
    for cell in PHASES[args.phase]:
        folder = args.root / f'{cell}-f3v8-s0'
        cells.append(trace_cell(p, logs, cell, folder, args.build, V8, args.diagnose_capped))
        print(cell, 'verified', len(cells[-1]['episodes']), file=sys.stderr, flush=True)
    rows = [e for c in cells for e in c['episodes']]
    totals = dict(native=len(rows), identical=sum(e['same_outcome_and_store'] for e in rows),
                  unscored=sum(bool(e['stop']) for e in rows), lost=sum(e['lost'] for e in rows),
                  requests=sum(e['requests'] for e in rows), matched=sum(e['matched_requests'] for e in rows),
                  losses_with_b_pass_on_v8=sum(e['lost'] and e['b_on_v8'] is True for e in rows))
    totals.update(attempts=totals['requests'], admitted=sum(e['admitted'] for e in rows),
                  refused=sum(len(e['refused']) for e in rows), affected_episodes=sum(bool(e['refused']) for e in rows),
                  matched_admitted=sum(e['matched_admitted'] for e in rows))
    assert totals['attempts'] == totals['admitted'] + totals['refused']
    result = dict(diagnostic_mode=args.diagnose_capped, phase_pass_eligible=False if totals['refused'] else None,
                  local_refusal=dict(result=LOCAL_FAILURE, elapsed=0, evaluator_sha256=digest(EVALUATOR)) if totals['refused'] else None,
                  phase=args.phase, build=args.build, sha256=V8, baseline=B, script_sha256=digest(Path(__file__)),
                  player_sha256=digest(PLAY), cells=cells, totals=totals,
                  method='Same-recording B uses only matching requests. Historical first differences compare separate runs. '
                         'First reply compares message content and tool functions, excluding generated call IDs. First decision compares shared checkout checks. '
                         'Historical differences alone do not attribute a loss to code or model behavior.')
    if args.json:
        assert not args.json.exists(), args.json
        save(args.json, result)
        print(totals, args.json)
    else:
        print(json.dumps(result, indent=2))
    return int(bool(totals['unscored'] or totals['refused']))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('build')
    parser.add_argument('sha')
    parser.add_argument('--json', type=Path)
    parser.add_argument('--diagnose-capped', action='store_true', help='Replay recorded local refusals for diagnosis only')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        try:
            sys.exit(main(parser.parse_args()))
        except (AssertionError, KeyError, ValueError, OSError) as exc:
            print('Invalid or incomplete trace evidence.', repr(exc), file=sys.stderr)
            sys.exit(2)
