"""Recompute the historic width comparison with alternative grouping rules.

Run on the local public feedback harvest. Only aggregate counts are printed.
"""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import sys


REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'forks/fork_2/analysis/tools'))
import field_divergence as field
import item_match_probe as item_match
import race_process_probe as process
import shopper_replies as shopper


def target(message):
    match = item_match.QUESTION.search(message)
    if match and match.group(2):
        return ' '.join(match.group(2).lower().split())
    return None


def describe(runs, observed):
    spread = shopper.reply_spread(runs)
    tasks = defaultdict(list)
    replies = Counter()
    multiple = Counter()
    after_confusion = defaultdict(Counter)
    for run in runs:
        tasks[run['task']].append(run)
    for group in tasks.values():
        sizes = Counter(len(r['order']) for r in group if r['placed'] and r['order'])
        if not sizes or sizes.most_common(1)[0][0] <= 1:
            continue
        vocabulary = sorted({p for r in group for m, _ in r['pairs']
                             for p in process.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
        for run in group:
            run['heard'] = set()
            run['questions'] = []
            run['pairs_seen'] = set()
            widths = []
            previous = None
            for message, reply in run['pairs']:
                kind, properties = shopper.reply_class(reply, spread, vocabulary)
                if kind == 'requirement':
                    run['heard'].update(properties)
                    for hit in item_match.CATEGORY.finditer(reply):
                        category = hit.group(2).strip().lower()
                        for prop in shopper.named(hit.group(1), vocabulary) or properties:
                            run['pairs_seen'].add((category, prop))
                asked = process.asked_properties(message)
                if previous and asked:
                    old_message, old_asked = previous
                    old_target, new_target = target(old_message), target(message)
                    if asked & old_asked:
                        if old_target and new_target:
                            group_name = 'same item text' if old_target == new_target else 'changed item text'
                        else:
                            group_name = 'missing item text'
                        cell = after_confusion[group_name]
                        cell['n'] += 1
                        cell['requirement'] += kind == 'requirement'
                        cell['shared property disclosed'] += bool(kind == 'requirement' and asked & old_asked & properties)
                        cell['identical question'] += old_message == message
                        cell['identical with requirement'] += old_message == message and kind == 'requirement'
                previous = (message, asked) if asked and kind == 'confused' else None
                if asked:
                    run['questions'].append((asked, kind, properties))
                    widths.append(len(asked))
                    replies[kind] += 1
            run['first'] = None
            run['history'] = None
            if widths:
                run['first'] = 'single' if widths[0] == 1 else 'stacked'
                share = widths.count(1) / len(widths)
                if share >= 2 / 3:
                    run['history'] = 'single'
                elif share <= 1 / 3:
                    run['history'] = 'stacked'
        counts = Counter(p for r in group for p in r['heard'])
        held = {p for p, n in counts.items() if n >= 2}
        pair_counts = Counter(pair for r in group for pair in r['pairs_seen'])
        observed.extend(category for (category, p), n in pair_counts.items() if n >= 2 and p in held)
        if held:
            for run in group:
                run['coverage'] = len(run['heard'] & held) / len(held)
                for asked, kind, properties in run['questions']:
                    overlap = asked & held
                    if len(overlap) >= 2:
                        matched = kind == 'requirement' and overlap & properties
                        multiple['matched' if matched else kind] += 1
            yield group
    print('all parsed multi-item questions', sum(replies.values()), dict(replies))
    print('two or more inferred properties', sum(multiple.values()), dict(multiple))
    for label, cell in sorted(after_confusion.items()):
        print('after confusion, overlap by property name,', label, dict(cell))


def compare(tasks, policy, paired_agent=False):
    gaps = []
    sizes = Counter()
    for group in tasks:
        strata = defaultdict(lambda: defaultdict(list))
        for run in group:
            if run[policy]:
                key = run['agent'] if paired_agent else 'field'
                strata[key][run[policy]].append(run)
        pairs = []
        for groups in strata.values():
            if not (groups['single'] and groups['stacked']):
                continue
            sizes.update({label: len(rows) for label, rows in groups.items()})
            sizes['strata'] += 1
            pairs.append([mean(r[k] for r in groups['single']) - mean(r[k] for r in groups['stacked'])
                          for k in ('coverage', 'passed')])
        if pairs:
            gaps.append([mean(column) for column in zip(*pairs)])
    print(policy, 'within agent' if paired_agent else 'field', 'tasks', len(gaps), dict(sizes),
          'coverage and pass gaps (pp)', [round(mean(c) * 100, 2) for c in zip(*gaps)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', nargs='+', type=Path)
    previous = set()
    for raw in parser.parse_args().raw:
        observed = []
        print(raw.parent.name)
        tasks = list(describe(field.load(str(raw)), observed))
        print('multi-item tasks with known properties', len(tasks))
        print('task/category/property triples, distinct phrases, triples with a previously seen category',
              len(observed), len(set(observed)), sum(category in previous for category in observed))
        previous.update(observed)
        matched = [g for g in tasks if {'single', 'stacked'} <= {r['history'] for r in g}]
        singles = [r for g in matched for r in g if r['history'] == 'single']
        switched = [r for r in singles if r['first'] == 'stacked']
        print('history singles, first stacked, paced first', len(singles), len(switched),
              sum(r['questions'][0][1] == 'pacing' for r in switched))
        for policy in ('history', 'first'):
            compare(matched, policy)
            compare(tasks, policy, paired_agent=True)


if __name__ == '__main__':
    main()
