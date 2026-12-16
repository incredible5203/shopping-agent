"""Register conservative labels and grouping keys for development races 49–54.

Run with `--input-root` pointing to the existing v21 replay work directories.
Output is JSONL. Add `--rows` to emit each episode and each refusal template.
The recorded validator pass proves a valid placed order. Failed or declined
outcomes remain unknown without an independently checkable violation. This
tool reads recorded evidence and never runs a candidate or reconstructs payable.
"""

import argparse
import hashlib
import importlib.util
import json
import pickle
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


FORK = Path(__file__).resolve().parents[2]
ROLE_DIR = FORK / 'analysis/v21-instruments/replay'
ENGINE = FORK / 'analysis/e2-judge/replay/engine51.py'
RACES = range(49, 55)
LISTING = re.compile(r'\bp-[0-9a-f]{12}\b')
UUID = re.compile(r'\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b')
NUMBER = re.compile(r'(?<!\w)[+-]?\d+(?:[.,]\d+)*(?!\w)')
VETO = re.compile(r"(?:no[, ]+)?(?:do not|don't) (?:buy anything|place any order|order anything)[.!]?")


class PlainRecords(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError(f'not a plain replay record: {module}.{name}')


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def emit(value):
    print(canonical(value), flush=True)


def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def text_hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def refusal_template(text):
    normal = ' '.join(unicodedata.normalize('NFKC', text).casefold().split())
    return NUMBER.sub('{number}', LISTING.sub('{listing}', UUID.sub('{id}', normal)))


def checkout_refusals(engine, roles, calls):
    for call in calls:
        if call['role'] != 'buy' or roles.classify(engine, call['obs']) != 'refused':
            continue
        outer = engine.unwrap(call['obs'])
        clauses = outer.get('refusal') if isinstance(outer, dict) else None
        if not isinstance(clauses, list):
            clauses = [clauses]
        templates = [refusal_template(clause) for clause in clauses if isinstance(clause, str) and clause.strip()]
        yield call['step'], templates


def universal_veto(body, final_step):
    """Use only the last text shopper reply preceding an accepted checkout."""
    if final_step is None:
        return None
    messages = [row for row in body.get('interaction', [])
                if row['step_index'] < final_step and row.get('shopper_message') is not None]
    if not messages:
        return None
    reply = messages[-1]['shopper_message']
    if isinstance(reply, str) and VETO.fullmatch(' '.join(reply.casefold().split())):
        return {'veto_step': messages[-1]['step_index'], 'checkout_step': final_step, 'clause': reply}
    return None


def judge(body, checkout_step):
    if not body:
        return 'unknown', 'missing body', None
    if body.get('termination_code') != 'placed_order':
        return 'unknown', 'no placed order', None
    veto = universal_veto(body, checkout_step)
    if body.get('passed') is True:
        if veto:
            return 'unknown', 'pass conflicts with recorded universal veto', veto
        return 'valid', 'passing placed order', None
    if veto and body.get('passed') is False:
        return 'invalid', 'accepted checkout after universal veto', veto
    return 'unknown', 'failed placed order without independent proof', None


def duplicate_count(counter, units='episodes'):
    return {'groups': sum(count > 1 for count in counter.values()),
            units: sum(count for count in counter.values() if count > 1)}


def label_counts(counter):
    return {name: counter[name] for name in ('valid', 'invalid', 'unknown')}


def analyze(race, root, roles, include_rows):
    directory = root / f'v21-replay{race}'
    episodes_path = directory / f'eps{race}.pkl'
    roles_path = directory / f'roles{race}.json'
    source_hashes = {path.name: file_hash(path) for path in (episodes_path, roles_path)}
    spec = importlib.util.spec_from_file_location(f'v22_race_{race}', ENGINE)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    state = roles.load(engine, roles_path)
    with episodes_path.open('rb') as source:
        entries = PlainRecords(source).load()
    tasks, queries, labels, reasons, failures = (Counter() for _ in range(5))
    template_text, template_counts, template_groups = {}, Counter(), Counter()
    event_counts = Counter()
    digest = hashlib.sha256()
    for entry in entries:
        body = entry.get('body') or {}
        task = body.get('task_id') or entry.get('task')
        if task:
            tasks[task] += 1
        request = body.get('query')
        query = text_hash(request) if isinstance(request, str) and request.strip() else None
        if query:
            queries[query] += 1
        calls = engine.calls_of(body)
        final = engine.final_buy(calls)
        checkout_step = calls[final]['step'] if final is not None else None
        label, reason, evidence = judge(body, checkout_step)
        labels[label] += 1
        reasons[reason] += 1
        if body.get('failure_category'):
            failures[body['failure_category']] += 1

        refusal_rows = []
        for step, templates in checkout_refusals(engine, roles, calls):
            template_ids = [text_hash(template) for template in templates]
            for ident, text in zip(template_ids, templates):
                template_text[ident] = text
            template_counts.update(template_ids)
            group = text_hash(canonical(sorted(template_ids))) if template_ids else None
            if group:
                template_groups[group] += 1
            event_counts['text events' if template_ids else 'no text events'] += 1
            refusal_rows.append({'step': step, 'group': group, 'templates': template_ids})

        label_row = {'kind': 'episode', 'race': race, 'episode': entry.get('eid'), 'agent': entry.get('aid'),
                     'task': task, 'query_sha256': query, 'label': label, 'reason': reason, 'evidence': evidence,
                     'termination': body.get('termination_code'), 'recorded_steps': body.get('step_count'),
                     'accepted_checkout_step': checkout_step, 'refusal_events': refusal_rows}
        digest.update((canonical(label_row) + '\n').encode('utf-8'))
        if include_rows:
            emit(label_row)

    if any(file_hash(directory / name) != checksum for name, checksum in source_hashes.items()):
        raise ValueError(f'race {race}: an input changed during labeling')
    if include_rows:
        for ident, count in sorted(template_counts.items()):
            emit({'kind': 'refusal_template', 'race': race, 'id': ident, 'text': template_text[ident], 'count': count})
    emit({'kind': 'race', 'race': race, 'source_sha256': source_hashes, 'episode_labels_sha256': digest.hexdigest(),
          'episodes': len(entries), 'labels': label_counts(labels), 'reasons': reasons, 'validator_failures': failures,
          'task_ids': len(tasks), 'repeated_task_ids': duplicate_count(tasks),
          'public_queries': sum(queries.values()), 'identical_public_queries': duplicate_count(queries),
          'refusal_events': event_counts, 'refusal_templates': len(template_counts),
          'repeated_refusal_template_groups': duplicate_count(template_groups, 'events'),
          'worlds_with_validated_replay_roles': sorted(roles.scored_worlds(state))})
    return tasks, queries, labels, template_groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-root', type=Path, required=True)
    parser.add_argument('--race', type=int, action='append', choices=RACES)
    parser.add_argument('--rows', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(ROLE_DIR))
    import roles_v21 as roles

    totals = [Counter() for _ in range(4)]
    races = list(dict.fromkeys(args.race or RACES))
    emit({'kind': 'registration', 'races': races, 'engine_sha256': file_hash(ENGINE),
          'roles_reader_sha256': file_hash(ROLE_DIR / 'roles_v21.py'), 'labeler_sha256': file_hash(Path(__file__))})
    for race in races:
        for total, current in zip(totals, analyze(race, args.input_root.resolve(), roles, args.rows)):
            total.update(current)
    tasks, queries, labels, template_groups = totals
    emit({'kind': 'development_summary', 'races': races, 'labels': label_counts(labels),
          'repeated_task_ids': duplicate_count(tasks), 'identical_public_queries': duplicate_count(queries),
          'repeated_refusal_template_groups': duplicate_count(template_groups, 'events')})


if __name__ == '__main__':
    main()
