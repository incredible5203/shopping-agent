"""Per task, on the harvested catalogue (an approximation of a category read to its end): how many in-category,
in-budget, in-stock listings with a detail record state every stated requirement (audited D14), how many are
contradicted, how many unknown; which stated requirements no read record can evidence (no key for the property and
the value not written: D14 unverifiable); and what the decision rule would do with full information."""
import json
import sys
from collections import Counter

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import audit_replica as A  # noqa: E402
import x0checks as X  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/catalogue-rule.json'


def evidenced(pid, row):
    facts = A.REP.facts(pid) or {}
    state = X.state_for('v34', pid, facts, A.REP.row(pid).get('name'), '')
    wanted = state.property_words(row['field'])
    has_key = any(state.same_property(state.property_words(name), wanted) for name in facts)
    text = json.dumps(facts).casefold() + ' ' + str(A.REP.row(pid).get('name', '')).casefold()
    writes = isinstance(row['value'], str) and row['value'].casefold() in text
    return has_key or writes


def main():
    out = {}
    for task in sorted(A.REP.tasks):
        spec = A.compiled(task)
        infeasible = (A.REP.tasks[task]['labels'].get('decline') or {}).get('category') == 'correct'
        pool = [pid for pid, r in A.REP.catalogue.items() if r['row'].get('aisle_name') == spec['aisle']
                and A.price(pid) is not None and A.price(pid) <= spec['budget'] and r['row'].get('stock_ok') is not False
                and A.REP.facts(pid) is not None]
        verifiable = [row for row in spec['rows'] if any(evidenced(pid, row) for pid in pool)]
        unverifiable = [row['field'] for row in spec['rows'] if row not in verifiable]
        counts = Counter()
        fits, unknowns = [], []
        for pid in pool:
            res = [A.attr('any', task, pid, row, spec['kind']) for row in spec['rows']]
            vres = [A.attr('any', task, pid, row, spec['kind']) for row in verifiable]
            if False in res:
                counts['contradicted'] += 1
            elif all(r is True for r in vres):
                counts['fits_on_evidence'] += 1
                fits.append(pid)
            else:
                counts['unknown'] += 1
                unknowns.append(pid)
        key = (lambda pid: (A.price(pid), pid)) if spec['cheapest'] else (lambda pid: (pid,))
        pick = sorted(fits, key=key)[0] if fits else None
        fit_labels = Counter(A.judge(task, pid) or 'unjudged' for pid in fits)
        unknown_labels = Counter(A.judge(task, pid) or 'unjudged' for pid in unknowns)
        out[task] = {'infeasible': infeasible, 'cheapest': spec['cheapest'], 'pool': len(pool),
                     'unverifiable_clauses': unverifiable, **counts,
                     'fit_labels': dict(fit_labels), 'unknown_labels': dict(unknown_labels),
                     'rule_full_read': 'decline' if pick is None else 'buy ' + pick,
                     'rule_full_read_label': ((A.REP.tasks[task]['labels'].get('decline') or {}).get('category')
                                              if pick is None else A.judge(task, pick))}
        print(task, json.dumps(out[task]))
    json.dump(out, open(OUT, 'w'), indent=1)


if __name__ == '__main__':
    main()
