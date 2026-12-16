"""Reproduce the v22 P1 paired question-trial decision from saved run data.

The shopper's exact recorded reveal is matched to the requirement on the item
to which the replica routed the reply. The order judge supplies terminal goal
classifications. These measurements also cover declined baskets.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'forks/fork_1'))
from replica_basket import RW, _reveal_text  # noqa: E402


V21_SHA = '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
CELLS = ('KP6', 'KL6')
SEEDS = range(4)
P1_BASKET_LIMIT = 0.32
CELL_VARIANTS = {
    'KP6': {'ask_rule', 'tied_budgets', 'list_names', 'pacing_shopper', 'pacing_half'},
    'KL6': {'ask_rule', 'tied_budgets', 'no_pacing'},
}
METRICS = (
    'requirements', 'requirements_named', 'requirements_heard', 'goals_reached',
    'goals_questioned', 'goals_correct', 'all_requirements_heard', 'complete_baskets',
    'declines', 'unfinished', 'pacing_replies', 'followup_opportunities', 'delivered_followups',
)


def json_file(path):
    return json.loads(path.read_text(encoding='utf-8'))


def json_lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def pin_matches(record, expected):
    artifacts = record.get('artifacts', {})
    return len(artifacts) == 1 and all(len(entry) == 2 and entry[1] == expected for entry in artifacts.values())


def run_id(path):
    match = re.fullmatch(r'(KP6|KL6)[_-].*[-_]s([0-3])', path.name)
    if not match:
        raise ValueError(f'expected a KP6/KL6 seed folder, got {path}')
    return match[1], int(match[2])


def property_key(need):
    return ' '.join(re.split(r'[\s_-]+', str(need['field']).casefold().strip()))


def names(text, need):
    labels = [need['field'], *(need.get('aliases') or [])]
    return any(RW.names_property(text, label) for label in labels if label)


def score(world, trace, task_data):
    tasks = world['task'].split('+')
    messages = world['messages']
    replies = world['replies']
    routed = world['routed']
    if len(set(tasks)) != len(tasks) or not len(messages) == len(replies) == len(routed):
        raise ValueError(f'invalid shopper log for {world["task"]}')
    if set(routed) - set(tasks):
        raise ValueError(f'unknown routed goal for {world["task"]}')
    needs_by_item = {task: task_data[task].get('hidden_needs', []) or [] for task in tasks}
    requirements = {(task, property_key(need)) for task, needs in needs_by_item.items() for need in needs}
    named, revealed = Counter(), Counter()
    reveals_at = {}
    for index, (question, reply, task) in enumerate(zip(messages, replies, routed)):
        for need in needs_by_item[task]:
            key = task, property_key(need)
            if names(question, need):
                named[key] += 1
            if _reveal_text(reply, need):
                revealed[key] += 1
                reveals_at.setdefault(key, []).append(index)

    paces = sorted({row['message_index'] for row in world['shopper_log'] if row.get('kind') == 'pacing'})
    if any(not isinstance(i, int) or not 0 <= i < len(messages) for i in paces):
        raise ValueError(f'invalid pacing indices for {world["task"]}')
    opportunities = [i for i in paces if i + 2 < world['message_limit']]
    follows = []
    search_from = 0
    for event in trace:
        if event.get('kind') != 'paced_followup':
            continue
        record = dict(event)
        if not record.get('delivered'):
            follows.append(record)
            continue
        index = next((i for i in range(search_from, len(messages)) if messages[i] == record.get('question')), None)
        if index is None:
            raise ValueError(f'delivered Q question missing from the world log for {world["task"]}')
        search_from = index + 1
        item = routed[index]
        pace_index = next((i for i in reversed(paces) if i < index - 1 and routed[i] == item
                           and item in routed[i + 1:index]), None)
        record.update(index=index, routed_task=item, pace_index=pace_index, reply=replies[index])
        record['revealed_deferred'] = [
            key[1] for key, positions in reveals_at.items()
            if key[0] == item and index in positions and pace_index is not None
            and any(property_key(need) == key[1] and names(messages[pace_index], need)
                    for need in needs_by_item[item])
        ]
        follows.append(record)

    verdict = world['basket_verdict']
    if verdict['tasks'] != tasks:
        raise ValueError(f'world and verdict goal lists differ for {world["task"]}')
    categories = {row['task']: row['category'] for row in verdict['parts']}
    if set(categories) - set(tasks):
        raise ValueError(f'verdict has unrecognized goals for {world["task"]}')
    metrics = dict(
        requirements=len(requirements), requirements_named=len(named), requirements_heard=len(revealed),
        goals_reached=verdict['items_covered'], goals_questioned=len(set(routed)),
        goals_correct=sum(category == 'correct' for category in categories.values()),
        all_requirements_heard=int(requirements <= revealed.keys()),
        complete_baskets=int(bool(verdict['complete'])), declines=int(bool(verdict['declined'])),
        unfinished=int(not verdict['finished']), pacing_replies=len(paces),
        followup_opportunities=len(opportunities),
        delivered_followups=sum(
            bool(row.get('delivered')) and row.get('pace_index') is not None for row in follows
        ),
    )
    return {
        'metrics': metrics, 'named': sorted(named), 'revealed': sorted(revealed),
        'reveal_indices': reveals_at, 'categories': categories, 'paces': paces,
        'world_contract': {key: world[key] for key in ('variants', 'contract_style', 'message_limit',
                                                       'max_steps', 'page_size')},
        'follows': follows, 'messages': [
            {'index': i, 'item': item, 'question': question, 'reply': reply}
            for i, (item, question, reply) in enumerate(zip(routed, messages, replies))
        ],
    }


def read_arm(folders, expected_sha, task_data):
    seen_runs = set()
    out = {}
    runs = []
    for folder in folders:
        cell, seed = run_id(folder)
        if (cell, seed) in seen_runs:
            raise ValueError(f'duplicate run for {cell} seed {seed}')
        seen_runs.add((cell, seed))
        plan = json_file(folder / 'plan.json')
        summary = json_file(folder / 'summary.json')
        if any(not pin_matches(doc, expected_sha) or doc['dry'] for doc in (plan, summary)):
            raise ValueError(f'wrong artifact or dry run in {folder}')
        limit = plan['limit_usd']
        if not 0 < limit <= P1_BASKET_LIMIT or summary['limit_usd'] != limit:
            raise ValueError(f'wrong plan or recorded cost limit in {folder}')
        if summary['refused_by_limit'] or not 0 <= summary['spent_usd'] <= limit + 1e-8:
            raise ValueError(f'cost gate failed in {folder}')
        episodes = json_lines(folder / 'episodes.jsonl')
        expected = {tuple(job) for job in plan['jobs']}
        executed = {(ep['slot'], ep['task']) for ep in episodes}
        if len(episodes) != 4 or len(expected) != 4 or expected != executed:
            raise ValueError(f'expected exactly four planned and recorded baskets in {folder}')
        runs.append({'cell': cell, 'seed': seed, 'path': str(folder), 'paid_usd': summary['spent_usd']})
        for episode in episodes:
            task = episode['task']
            slot = episode['slot']
            if episode['error'] or episode['hung'] or (slot, task) not in expected:
                raise ValueError(f'episode failed or hung in {folder} for {task}')
            basename = f'{slot}-{task}.json'
            world = json_file(folder / 'worlds' / basename)
            trace = json_file(folder / 'events' / basename)
            if world['task'] != task or world['harness_errors'] or len(task.split('+')) != 6:
                raise ValueError(f'world evidence failed in {folder} for {task}')
            variants = set(world['variants'])
            if not CELL_VARIANTS[cell] <= variants or ('pacing_shopper' in variants) != (cell == 'KP6'):
                raise ValueError(f'wrong shopper or basket contract in {folder} for {task}')
            if world['basket_verdict']['complete'] != episode['verdict']['correct']:
                raise ValueError(f'world and episode verdicts differ in {folder} for {task}')
            out[cell, seed, task] = score(world, trace, task_data)
    if seen_runs != {(cell, seed) for cell in CELLS for seed in SEEDS}:
        raise ValueError('each arm requires one run per KP6/KL6 cell and seed 0–3')
    for cell in CELLS:
        basket_sets = [{task for c, s, task in out if c == cell and s == seed} for seed in SEEDS]
        if any(tasks != basket_sets[0] for tasks in basket_sets[1:]):
            raise ValueError(f'{cell} does not have the same four baskets across seeds')
    return out, runs


def metric_totals(rows):
    return {key: sum(row['metrics'][key] for row in rows) for key in METRICS}


def metric_delta(base, trial):
    return {key: trial[key] - base[key] for key in METRICS}


def pair_rows(base, trial, key):
    cell, seed, task = key
    if base['world_contract'] != trial['world_contract']:
        raise ValueError(f'paired world contracts differ for {cell} seed {seed} basket {task}')
    gains = sorted(set(trial['revealed']) - set(base['revealed']))
    losses = sorted(set(base['revealed']) - set(trial['revealed']))
    follows = trial['follows']
    deferred = {(event['routed_task'], label) for event in follows if 'routed_task' in event
                for label in event['revealed_deferred']}
    other_item_losses = [
        {'requirement': loss, 'baseline_message_indices': base['reveal_indices'][loss],
         'candidate_displacements': [
             event for event in follows if event.get('index') in base['reveal_indices'][loss]
         ]}
        for loss in losses
    ]
    return {
        'cell': cell, 'seed': seed, 'basket': task,
        'baseline': base['metrics'], 'trial': trial['metrics'],
        'delta': metric_delta(base['metrics'], trial['metrics']),
        'baseline_goals': base['categories'], 'trial_goals': trial['categories'],
        'baseline_pacing_indices': base['paces'], 'trial_pacing_indices': trial['paces'],
        'baseline_messages': base['messages'], 'trial_messages': trial['messages'],
        'followups': follows, 'reveal_gains': gains, 'deferred_gains': sorted(deferred & set(gains)),
        'reveal_losses': other_item_losses,
        'lost_complete': bool(base['metrics']['complete_baskets'] and not trial['metrics']['complete_baskets']),
    }


def summarize(base, trial, unpaced_control, explanations):
    if base.keys() != trial.keys():
        raise ValueError('paired cell, seed and basket keys differ across arms')
    pairings = [pair_rows(base[key], trial[key], key) for key in sorted(base)]
    cells = {}
    unresolved = []
    for cell in CELLS:
        baselines = metric_totals([v for key, v in base.items() if key[0] == cell])
        trials = metric_totals([v for key, v in trial.items() if key[0] == cell])
        tasks = {}
        for basket in sorted({key[2] for key in base if key[0] == cell}):
            per_arm = [metric_totals([v for key, v in arm.items() if key[0] == cell and key[2] == basket])
                       for arm in (base, trial)]
            tasks[basket] = {'baseline': per_arm[0], 'trial': per_arm[1],
                             'delta': metric_delta(*per_arm)}
        cells[cell] = {'baseline': baselines, 'trial': trials, 'delta': metric_delta(baselines, trials),
                       'baskets_across_seeds': tasks}

    for pair in pairings:
        prefix = f'{pair["cell"]}/s{pair["seed"]}/{pair["basket"]}'
        if pair['lost_complete'] and not explanations.get(f'{prefix}/complete'):
            unresolved.append(f'{prefix}/complete')
        for entry in pair['reveal_losses']:
            key = f'{prefix}/reveal/{"/".join(entry["requirement"])}'
            if not explanations.get(key):
                unresolved.append(key)

    kp6 = cells['KP6']
    kl6 = cells['KL6']
    positive = sum(row['delta']['requirements_heard'] > 0 for row in kp6['baskets_across_seeds'].values())
    rules = {
        'real_followup_exposure': kp6['trial']['delivered_followups'] > 0,
        'more_kp6_requirements_heard': kp6['delta']['requirements_heard'] > 0,
        'gain_on_two_distinct_kp6_baskets': positive >= 2,
        'no_net_loss_kp6_all_requirements_heard': kp6['delta']['all_requirements_heard'] >= 0,
        'no_net_loss_kp6_correct_goals': kp6['delta']['goals_correct'] >= 0,
        'no_net_loss_kp6_complete_baskets': kp6['delta']['complete_baskets'] >= 0,
        'followups_have_prior_pacing_and_retry_on_the_same_item': all(
            not event.get('delivered') or event.get('pace_index') is not None
            for pair in pairings for event in pair['followups']
        ),
        'offline_unpaced_actions_identical': unpaced_control == 'PASS',
        'unpaced_kl6_has_no_q_trigger': (
            kl6['baseline']['pacing_replies'] == 0 and kl6['trial']['pacing_replies'] == 0
            and not any(pair['followups'] for pair in pairings if pair['cell'] == 'KL6')
        ),
        'no_unexplained_losses': not unresolved,
    }
    return {
        'decision': 'ADOPT_Q' if all(rules.values()) else 'RETAIN_V21_QUESTIONS',
        'rules': rules, 'positive_distinct_kp6_baskets': positive, 'unresolved_losses': unresolved,
        'loss_explanations': explanations, 'cells': cells, 'pairs': pairings,
        'scope': 'Four baskets per cell across four seeds; no extrapolation beyond these paired samples.',
        'metric_notes': 'Goals reached counts single cart lines assigned by the terminal judge; goals questioned counts '
                        'distinct shopper-routed items. All-requirements-heard includes baskets with zero held-back requirements.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', nargs='+', type=Path, required=True)
    parser.add_argument('--trial', nargs='+', type=Path, required=True)
    parser.add_argument('--unpaced-control', choices=('PASS', 'FAIL', 'UNKNOWN'), default='UNKNOWN',
                        help='result of the separately recorded offline action comparison')
    parser.add_argument('--loss-explanations', type=Path,
                        help='JSON map of reported loss keys to trace-based explanations')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    trial_sha = hashlib.sha256(runpy.run_path(str(Path(__file__).with_name('make_q.py')))['build']()).hexdigest()
    task_data = RW._read('tasks.json.gz')
    explanations = json_file(args.loss_explanations) if args.loss_explanations else {}
    if not isinstance(explanations, dict) or any(not isinstance(v, str) or not v.strip() for v in explanations.values()):
        raise ValueError('loss explanations must map each reported key to a trace-based explanation')
    base, base_runs = read_arm(args.baseline, V21_SHA, task_data)
    trial, trial_runs = read_arm(args.trial, trial_sha, task_data)
    report = summarize(base, trial, args.unpaced_control, explanations)
    report.update(baseline_sha256=V21_SHA, trial_sha256=trial_sha, baseline_runs=base_runs, trial_runs=trial_runs)
    report['paired_runs_paid_usd'] = sum(run['paid_usd'] for run in base_runs + trial_runs)
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps({key: report[key] for key in ('decision', 'rules', 'positive_distinct_kp6_baskets',
                                                   'unresolved_losses')}, indent=2))


if __name__ == '__main__':
    main()
