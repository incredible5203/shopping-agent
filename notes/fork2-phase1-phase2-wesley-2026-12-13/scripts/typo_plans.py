"""The misspelt-key condition (run_typos.py), read at the plan reply: what the plan model did with the misspelt key.

Reads run folders CELL-ARM-sSEED under roots given as ROOT:ARM. For every held-back need of a whole episode (no
call refused, some spend) and the first plan reply of that episode: whether the reply picked the need's key by its
proper name, as listed (misspelt), or not at all, at which place, whether the reply carried words before the JSON,
and whether its "spelt" field (arms that have one) put the key right. Then the same need at the question: named by
the proper name, by the misspelt key, heard.

usage: python3 -I -B typo_plans.py ROOT:ARM [ROOT:ARM ...] [--lines]
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = [a for a in sys.argv[1:] if a != '--lines']
show = '--lines' in sys.argv
STORE = RW.Store.get()
norm = lambda s: ' '.join(re.findall('[a-z0-9]+', str(s).lower()))
joined = lambda s: ''.join(re.findall('[a-z0-9]+', str(s).lower()))
HEAD = 'You choose the questions a shopping agent sends'


def misspelt(field):
    parts = field.split(' ')
    if len(parts) >= 2:
        return ' '.join(parts[:-2] + [parts[-2] + parts[-1]])
    w = parts[0]
    at = next((i for i in range(len(w) // 2, len(w) - 1) if w[i] != w[i + 1]), None)
    return w if at is None else w[:at] + w[at + 1] + w[at] + w[at + 2:]


def reply_of(r):
    try:
        return r['response']['choices'][0]['message']['content'] or ''
    except Exception:
        return ''


def parsed(text):
    at = text.find('{"ask"') if '{"ask"' in text else text.find('{')
    before = text[:max(at, 0)].strip()
    body = text[max(at, 0):]
    for end in range(len(body), 0, -1):
        if body[end - 1] != '}':
            continue
        try:
            return before, json.loads(body[:end])
        except Exception:
            continue
    return before, {}


for spec in args:
    root, arm = spec.rsplit(':', 1)
    c = collections.Counter()
    by_field = collections.defaultdict(collections.Counter)
    lines = []
    for run in sorted(glob.glob(f'{root.rstrip("/")}/*-{arm}-s[0-9]*')):
        if not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl') or not os.path.exists(run + '/episodes.jsonl'):
            continue
        cell, _, seed = os.path.basename(run).rsplit('-', 2)
        plans, refused = {}, set()
        for line in open(run + '/calls.jsonl'):
            r = json.loads(line)
            if r.get('status') in (402, 403):
                refused.add(r.get('episode'))
            if HEAD in line[:8000] and r.get('episode') not in plans:
                msgs = (r.get('request') or {}).get('messages') or []
                prompt = msgs[-1].get('content') if msgs else ''
                if isinstance(prompt, list):
                    prompt = ' '.join(str(p.get('text') or '') for p in prompt if isinstance(p, dict))
                plans[r.get('episode')] = (str(prompt), reply_of(r))
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            if ep['episode'] in refused or not (ep.get('cost_usd') or 0):
                continue
            task = ep['task']
            w = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
            prompt, text = plans.get(ep['episode'], ('', ''))
            before, plan = parsed(text)
            picks = [norm(re.split(r'\s+(?:and|or)\s+|[/,;(]', str(p.get('label') or ''))[0]) for p in plan.get('ask') or [] if isinstance(p, dict)]
            spelt = {norm(k): norm(v) for k, v in (plan.get('spelt') or {}).items()} if isinstance(plan.get('spelt'), dict) else {}
            keys = [norm(m) for m in re.findall(r'^\s+\d+\. (.+?) \(on \d+', prompt[prompt.find('ATTRIBUTE KEYS SEEN'):], re.M)]
            c['episodes'] += 1
            c['plan replies with words before the JSON'] += len(before) > 20
            c['entries in spelt'] += len(spelt)
            c['entries in spelt that are not a misspelt need key'] += sum(1 for k in spelt if k not in {norm(misspelt(n['field'])) for n in STORE.tasks[task].get('hidden_needs') or []})
            for need in STORE.tasks[task].get('hidden_needs') or []:
                field, typo = norm(need['field']), norm(misspelt(need['field']))
                texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
                value = str(need.get('value') or '').lower()
                heard = any(x in texts or (value and value in str(x).lower()) for x in w.get('replies') or [])
                raw = right = False
                for q in w.get('messages') or []:
                    props = [norm(p) for p in RW.listed_properties(q)]
                    raw |= typo in props
                    right |= field in props
                shown = typo in keys
                proper_shown = field in keys
                at_proper = next((i for i, p in enumerate(picks) if p == field), None)
                at_typo = next((i for i, p in enumerate(picks) if p == typo), None)
                kind = 'proper name' if at_proper is not None and (at_typo is None or at_proper < at_typo) else ('as listed' if at_typo is not None else 'not picked')
                place = at_proper if kind == 'proper name' else at_typo
                fixed = spelt.get(typo) == field or (joined(spelt.get(typo, '')) == joined(field) and bool(spelt.get(typo)))
                c['needs'] += 1
                c['misspelt key shown to the plan model'] += shown
                c['proper key shown too'] += proper_shown
                c['plan: ' + kind] += 1
                c['plan: ' + kind + ', first three'] += place is not None and place < 3
                c['plan: spelt field puts the key right'] += fixed
                c['plan: proper name in a pick or in spelt'] += kind == 'proper name' or fixed
                c[('words', len(before) > 20, kind)] += 1
                by_field[field]['words ' + kind if len(before) > 20 else 'plain ' + kind] += 1
                c['question: proper name'] += right
                c['question: misspelt key'] += raw
                c['question: neither'] += not (raw or right)
                c['heard'] += heard
                c[('q', kind, 'proper' if right else ('misspelt' if raw else 'neither'))] += 1
                c[('heard', 'proper' if right else ('misspelt' if raw else 'neither'))] += heard
                by_field[field]['needs'] += 1
                by_field[field]['plan proper'] += kind == 'proper name'
                by_field[field]['plan as listed'] += kind == 'as listed'
                by_field[field]['spelt'] += fixed
                by_field[field]['q proper'] += right
                by_field[field]['heard'] += heard
                lines.append(f"{cell} {seed} {task} {field!r} as {typo!r}: plan {kind}{'' if place is None else ' at ' + str(place + 1)}, spelt {spelt.get(typo)!r}, words {len(before) > 20}, "
                             f"question {'proper' if right else ('misspelt' if raw else 'neither')}, heard {heard}")
    n = c['needs']
    if not n:
        continue
    print(f"=== {spec.split('/')[-1]}: whole episodes {c['episodes']}, held-back needs {n}; plan replies with words before the JSON {c['plan replies with words before the JSON']} of {c['episodes']} ===")
    print(f"   misspelt key shown to the plan model {c['misspelt key shown to the plan model']} of {n} (a key with the proper name shown too: {c['proper key shown too']})")
    print('   the plan reply: ' + '; '.join(f"{k} {c['plan: ' + k]} ({c['plan: ' + k + ', first three']} among the first three)" for k in ('proper name', 'as listed', 'not picked')))
    if c['entries in spelt']:
        print(f"   the spelt field: {c['entries in spelt']} entries, {c['plan: spelt field puts the key right']} put a held-back need's key right, {c['entries in spelt that are not a misspelt need key']} are about another key; "
              f"proper name in a pick or in spelt: {c['plan: proper name in a pick or in spelt']} of {n}")
    for flag in (True, False):
        tot = sum(c[('words', flag, k)] for k in ('proper name', 'as listed', 'not picked'))
        print(f"   replies {'with' if flag else 'without'} words before the JSON ({tot} needs): " + ', '.join(f"{k} {c[('words', flag, k)]}" for k in ('proper name', 'as listed', 'not picked')))
    print(f"   the question: proper name {c['question: proper name']}, misspelt key only {c['question: misspelt key'] - sum(c[('q', k, 'proper')] for k in ()) if False else sum(c[('q', k, 'misspelt')] for k in ('proper name', 'as listed', 'not picked'))}, "
          f"neither {c['question: neither']}; heard {c['heard']} of {n} ({c['heard'] / n:.0%}): after the proper name {c[('heard', 'proper')]}, after the misspelt key only {c[('heard', 'misspelt')]}, "
          f"never asked {c[('heard', 'neither')]}")
    for k in ('proper name', 'as listed', 'not picked'):
        print(f"      plan {k:12s} -> question by the proper name {c[('q', k, 'proper')]:3d}, by the misspelt key only {c[('q', k, 'misspelt')]:3d}, neither {c[('q', k, 'neither')]:3d}")
    print('   by property: ' + '; '.join(f"{f}: plan proper {v['plan proper']}, as listed {v['plan as listed']}" + (f", spelt {v['spelt']}" if c['entries in spelt'] else '') + f", question proper {v['q proper']}, heard {v['heard']} of {v['needs']}"
                                         for f, v in sorted(by_field.items())))
    if c['plan replies with words before the JSON']:
        print('   by property, picks by the proper name / as listed: ' + '; '.join(
            f"{f}: with words {v['words proper name']} / {v['words as listed']}, without {v['plain proper name']} / {v['plain as listed']}" for f, v in sorted(by_field.items())))
    if show:
        for l in lines:
            print('      ' + l)
