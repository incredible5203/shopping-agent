"""The rebuild's finish rule applied to every real episode's own observations at its decision point (its finish
step, or its last step when it never finished): buy the top-ranked candidate no audited hard veto excludes
(audit_replica.rank_key, fixed before measurement); decline instead when no candidate is left, or when no read
candidate fits on evidence and no live candidate writes every verifiable requested value (decline_audit). Scored
with the replica judge (empirical labels, twins, validated rules); unjudged picks are reported apart."""
import json
import sys
from collections import Counter

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import replica_data as R  # noqa: E402
import audit_replica as A  # noqa: E402
import decline_audit as D  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/rule-sim.json'


def main():
    table = Counter()
    for episode in A.REP.episodes:
        v = R.view(A.REP, episode)
        spec = A.compiled(v['task'])
        upto = v['finish'][2] if v['finish'] else 10 ** 6
        needs = [n for n in spec['needs'] if A.revealed(v['task'], v['replies'], n, upto)]
        infeasible = (A.REP.tasks[v['task']]['labels'].get('decline') or {}).get('category') == 'correct'
        pick = A.decision_rule_pick(v, upto, spec, needs)
        cond = D.conditions(v, spec, upto, needs)
        for variant, declines in (('d20_literal', pick is None), ('d20_plus_zero_fit', pick is None or cond['zero_fit_zero_written_verifiable'])):
            if declines:
                outcome = 'correct' if infeasible else 'wrong_decline'
            else:
                label = A.judge(v['task'], pick)
                outcome = 'unjudged' if label is None else 'correct' if label == 'correct' else label
            agent = 'agent_correct' if v['passed'] else 'agent_' + v['category']
            observed = 'observed' if v['seen'] else 'nothing_observed'
            table[variant, 'all', outcome] += 1
            table[variant, observed, outcome] += 1
            if v['seen']:
                table[variant, 'observed_' + ('infeasible' if infeasible else 'feasible'), outcome] += 1
                table['agent_itself', 'observed_' + ('infeasible' if infeasible else 'feasible'), 'correct' if v['passed'] else 'wrong'] += 1 if variant == 'd20_literal' else 0
                table['agent_itself', 'observed', 'correct' if v['passed'] else 'wrong'] += 1 if variant == 'd20_literal' else 0
            table[variant, agent, outcome] += 1
            table[variant, 'infeasible' if infeasible else 'feasible', outcome] += 1
    out = {}
    for (variant, group, outcome), n in sorted(table.items()):
        out.setdefault(variant, {}).setdefault(group, {})[outcome] = n
    json.dump(out, open(OUT, 'w'), indent=1)
    for variant, groups in out.items():
        for group, outcomes in groups.items():
            total = sum(outcomes.values())
            judged = total - outcomes.get('unjudged', 0)
            print(f"{variant:20} {group:28} n={total:5} correct={outcomes.get('correct', 0):5} ({outcomes.get('correct', 0) / max(judged, 1):.3f} of judged) {outcomes}")


if __name__ == '__main__':
    main()
