"""Decline conditions on real finishes: for every real decline and order, which candidate decline condition held at
the finish, on the episode's own observations. A condition that holds on a correct decline permits it; one that holds
on a wrong decline or a correct order would cause a wrong decline.

Conditions (listing evidence only, audited vetoes = category, budget, stock, audited D14 contradiction):
- d20_literal: every listing the episode saw is excluded by a hard veto (unopened rows count as unvetoed unless a
  row-level veto applies);
- d20_opened: every listing the episode opened in the requested category is vetoed (unopened rows ignored);
- value_chain_end: a search whose query carries a stated value was read to its end and every row in it is vetoed or
  it is empty;
- zero_positive: no opened in-category, in-budget listing states every stated requirement;
- v33_proof: a chain read to its end, no in-budget listing left unopened, every opened in-category listing vetoed."""
import json
import sys
from collections import Counter

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import replica_data as R  # noqa: E402
import audit_replica as A  # noqa: E402
import x0checks as X  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/decline-audit.json'


def conditions(v, spec, upto, needs):
    task = v['task']
    seen = {pid: s for pid, s in v['seen'].items() if s <= upto}
    opened = {pid for pid, s in v['opened'].items() if s <= upto}
    ev = {pid: A.listing_evidence(task, pid, spec, opened=pid in opened, needs=needs) for pid in seen}
    vetoed = {pid: A.hard_vetoed(e) for pid, e in ev.items()}
    in_cat = [pid for pid in opened if not ev[pid]['out_of_category']]
    values = [str(r['value']).casefold() for r in spec['rows'] if isinstance(r['value'], str)]
    value_chain = False
    for q in v['chains']:
        if not any(word in q.casefold() for value in values for word in value.split() if len(word) > 2):
            continue
        rows, complete = R.chain_state(v['chains'], q, upto)
        if complete and all(vetoed.get(pid, False) for pid in rows):
            value_chain = True
    def writes(pid):
        text = ' '.join(str(A.REP.row(pid).get(k) or '') for k in ('name', 'about_text'))
        if pid in opened:
            text += ' ' + json.dumps(A.REP.facts(pid) or {})
        return all(X.stem_overlap(text, value) for value in values) if values else False
    live = [pid for pid in seen if not ev[pid]['out_of_category'] and not ev[pid]['over_budget'] and not ev[pid]['out_of_stock']
            and False not in ev[pid]['stated_any'] and False not in ev[pid]['needs_any']]
    written = [pid for pid in live if writes(pid)]
    # D14 unverifiable clauses: no record the episode opened has a key named for the property or writes the value.
    def evidenced(pid, row):
        facts = A.REP.facts(pid) or {}
        state = X.state_for('v34', pid, facts, A.REP.row(pid).get('name'), '')
        wanted = state.property_words(row['field'])
        text = json.dumps(facts).casefold()
        return any(state.same_property(state.property_words(name), wanted) for name in facts) or (
            isinstance(row['value'], str) and X.stem_overlap(text, row['value']))
    verifiable = [i for i, row in enumerate(spec['rows']) if any(evidenced(pid, row) for pid in in_cat)]
    vvalues = [str(spec['rows'][i]['value']).casefold() for i in verifiable if isinstance(spec['rows'][i]['value'], str)]
    def writes_v(pid):
        text = ' '.join(str(A.REP.row(pid).get(k) or '') for k in ('name', 'about_text'))
        if pid in opened:
            text += ' ' + json.dumps(A.REP.facts(pid) or {})
        return all(X.stem_overlap(text, value) for value in vvalues)
    positive_v = [pid for pid in in_cat if not ev[pid]['over_budget'] and not ev[pid]['out_of_stock']
                  and False not in ev[pid]['needs_any'] and all(ev[pid]['stated_any'][i] is True for i in verifiable)
                  and False not in ev[pid]['stated_any']]
    written_v = [pid for pid in live if writes_v(pid)] if vvalues else live
    complete_any, pending = A.coverage(v, upto, spec)
    positive = [pid for pid in in_cat if not ev[pid]['over_budget'] and not ev[pid]['out_of_stock']
                and all(result is True for result in ev[pid]['stated_any'])]
    return {
        'd20_literal': all(vetoed.values()) if vetoed else True,
        'd20_opened': all(vetoed[pid] for pid in in_cat),
        'value_chain_end': value_chain,
        'zero_positive': not positive,
        'zero_positive_zero_written': not positive and not written,
        'zero_fit_zero_written_verifiable': not positive_v and not written_v,
        'v33_proof': complete_any and pending == 0 and all(vetoed[pid] for pid in in_cat),
        'opened_in_category': len(in_cat),
    }


def main():
    table = Counter()
    rows = []
    for episode in A.REP.episodes:
        v = R.view(A.REP, episode)
        if v['finish'] is None:
            continue
        kind, lines, upto = v['finish']
        spec = A.compiled(v['task'])
        needs = [n for n in spec['needs'] if A.revealed(v['task'], v['replies'], n, upto)]
        infeasible = (A.REP.tasks[v['task']]['labels'].get('decline') or {}).get('category') == 'correct'
        cond = conditions(v, spec, upto, needs)
        outcome = ('decline' if kind == 'decline' else 'order') + ('_correct' if v['passed'] else '_wrong')
        group = ('infeasible:' if infeasible else 'feasible:') + outcome
        table[group, 'total'] += 1
        for name, value in cond.items():
            if name != 'opened_in_category' and value:
                table[group, name] += 1
        rows.append({'episode': v['episode'], 'task': v['task'], 'group': group, **cond})
    out = {}
    for (group, name), count in sorted(table.items()):
        out.setdefault(group, {})[name] = count
    json.dump({'by_group': out, 'rows': rows}, open(OUT, 'w'), indent=1)
    for group, values in out.items():
        print(group, values)


if __name__ == '__main__':
    main()
