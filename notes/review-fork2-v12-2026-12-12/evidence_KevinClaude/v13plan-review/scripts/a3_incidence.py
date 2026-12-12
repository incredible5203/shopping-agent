"""A3: what public records show about process duties with hidden request texts.

1. process_requirement_missed runs, by ending: declined, ordered a passing run's exact order, ordered something else;
   and by whether the run heard every held-back property (field definition).
2. Approval-like messages (a message proposing the order after a cart add) and the tasks where they separate passing
   from failing runs with the same order.
3. Observable shapes behind A3's other groups: fees (a total differing from the line sum in a cart/checkout observation),
   numeric stock counts, partial adds (a cart line quantity lower than the add command's quantity).
"""
import collections, json, re, sys, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402

APPROVAL = re.compile(r"\b(?:shall|should|may|can|could) i (?:go ahead|place|order|buy|purchase|check ?out|proceed|complete|finali[sz]e|put (?:the|this|your) order)|"
                      r"\bapprov|\bconfirm (?:the|this|your|that) (?:order|basket|cart|purchase|selection)|\bok(?:ay)? to (?:order|buy|purchase|proceed|check ?out)|"
                      r"\bready to (?:order|buy|purchase|check ?out|place)|\bgo ahead (?:and|with)|\bplace (?:the|this|your) order\?|\bproceed with (?:the|this) (?:order|purchase)", re.I)


def main():
    for race in (49, 50, 51):
        runs, by, vocab, size, held, spread = C.prepare(race)
        passorders = {t: {r['order'] for r in g if r['passed'] and r['placed']} for t, g in by.items()}
        tab = collections.Counter()
        for r in runs:
            if r['category'] != 'process_requirement_missed':
                continue
            if not r['placed']:
                end = 'declined'
            elif r['order'] in passorders[r['task']]:
                end = "ordered a passing run's order"
            elif passorders[r['task']]:
                end = 'ordered another order (task has passes)'
            else:
                end = 'ordered (no run passed the task)'
            heard_all = held[r['task']] <= r['heard']
            tab[(size[r['task']], end, 'heard all held-back' if heard_all else 'missed a held-back')] += 1
        n = sum(tab.values())
        print(f'== race {race}: process_requirement_missed runs {n}')
        for k, v in sorted(tab.items(), key=lambda kv: -kv[1]):
            print(f'   {v:5d} {v / n:5.1%}  {k}')
        # approval-like messages
        appr_runs = [r for r in runs if any(APPROVAL.search(m) for m, _ in r['pairs'])]
        per_task = collections.defaultdict(lambda: collections.Counter())
        for r in runs:
            a = any(APPROVAL.search(m) for m, _ in r['pairs'])
            same = r['placed'] and r['order'] in passorders[r['task']]
            per_task[r['task']][(a, r['passed'], same, r['category'])] += 1
        likely = []
        for t, c in per_task.items():
            pass_appr = sum(v for (a, p, s, cat), v in c.items() if p and a)
            pass_noappr = sum(v for (a, p, s, cat), v in c.items() if p and not a)
            fail_same_noappr_proc = sum(v for (a, p, s, cat), v in c.items() if (not p) and s and (not a) and cat == 'process_requirement_missed')
            if pass_appr and not pass_noappr and fail_same_noappr_proc:
                likely.append((t, pass_appr, fail_same_noappr_proc))
        print(f'   runs sending an approval-like message: {len(appr_runs)} of {len(runs)}; agents: '
              + ', '.join(f'{a[:10]} {n}' for a, n in collections.Counter(r["agent"] for r in appr_runs).most_common(8)))
        print(f'   tasks where every passing run sent one and a same-order run without one failed on process: {len(likely)} {likely[:6]}')
        same_order_fail = collections.Counter((r['category']) for r in runs if (not r['passed']) and r['placed'] and r['order'] in passorders[r['task']])
        print(f"   failed runs that placed a passing run's exact order: {sum(same_order_fail.values())} {dict(same_order_fail)}")


if __name__ == '__main__':
    main()
