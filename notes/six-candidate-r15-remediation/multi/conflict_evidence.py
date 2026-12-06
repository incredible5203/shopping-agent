"""Record exact evidence for the two R15 MULTI test conflicts (read-only replays)."""
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_specialization_policy as T
from test_multi_r4_remediation import h
from test_six_candidate_r14_multi_source_debt import recorded_tf6


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def policy_conflict():
    tmp = Path(tempfile.mkdtemp(prefix='r15-policy-'))
    raw = subprocess.check_output(['git', 'show', T.COMMON + ':implementations/multi_optimizer/agent.py'], cwd=ROOT)
    assert hashlib.sha256(raw).hexdigest() == T.COMMON_HASHES['agent.py']
    (tmp / 'agent.py').write_bytes(raw)
    common = T.load(tmp / 'agent.py', 'r15_common')
    trial = T.load(ROOT / 'implementations/multi_optimizer/agent.py', 'r15_trial')
    out = {}
    for name, module in (('c_common_d90ceede', common), ('current_source', trial)):
        r = T.run_ordered(module, 28, ordered=False)
        out[name] = {'purchase': r['purchases'][0]['lines'][0]['id'] if r['purchases'] else None,
                     'questions': r['questions'], 'steps': r['steps'],
                     'calls': [c['name'] for c in r['calls']],
                     'asked': [c['args'].get('message') for c in r['calls'] if c['name'] == 'AskShopper']}
    return {'node': 'tests/test_multi_specialization_policy.py::test_no_ordered_objective_keeps_the_existing_discovery_policy',
            'original_expectation': "a['calls']==b['calls'] (current unordered-objective M0 calls identical to C-common d90ceede)",
            'contract': 'Plan M5/M0-A1: a dispatched property-local no-preference answer is discovery progress, not assent; M0 must not fall through to cart/quote work in the same iteration while affordable differing fields remain.',
            'runs': out}


def query1_defect():
    f = recorded_tf6()
    query = ('I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. Should that exact color/model '
             'sell out, keep the budget and stock requirement firm; try a different color of the same model before switching models.')
    request = f.tf6_contract()
    result = {'node': 'tests/test_six_candidate_r15_multi_acceptance.py::test_represented_selected_loss_recovers_same_model_other_colour[*-query1]',
              'predicate_quote': request['predicates'][1]['quote'], 'quote_in_query': request['predicates'][1]['quote'] in query, 'construction': {}}
    for label, base in (('current', ROOT / 'implementations/multi_optimizer'),):
        for name in ('agent.py', 'alternate.py'):
            module = h.load(base / name)
            try:
                (getattr(module, 'CandidateTable', None) or module.FrontierLedger)(query, f.tf6_tools(), request)
                result['construction'][label + ':' + name] = 'accepted'
            except Exception as exc:
                result['construction'][label + ':' + name] = repr(exc)
    for name in ('agent.py', 'alternate.py'):
        tmp = Path(tempfile.mkdtemp(prefix='r15-q1-')) / name
        tmp.write_bytes(subprocess.check_output(['git', 'show', '62b7640:implementations/multi_optimizer/' + name], cwd=ROOT))
        module = h.load(tmp)
        try:
            (getattr(module, 'CandidateTable', None) or module.FrontierLedger)(query, f.tf6_tools(), request)
            result['construction']['62b7640:' + name] = 'accepted'
        except Exception as exc:
            result['construction']['62b7640:' + name] = repr(exc)
    return result


if __name__ == '__main__':
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in [ROOT / 'implementations/multi_optimizer/agent.py', ROOT / 'implementations/multi_optimizer/alternate.py',
              ROOT / 'tests/test_multi_specialization_policy.py', ROOT / 'tests/test_six_candidate_r15_multi_acceptance.py']}
    record = {'inputs': inputs, 'policy_conflict': policy_conflict(), 'query1_fixture_defect': query1_defect()}
    with (HERE / (sys.argv[1] if len(sys.argv) > 1 else 'conflict-evidence.json')).open('x') as handle:
        json.dump(record, handle, indent=2); handle.write('\n')
    print(json.dumps({'policy': {k: (v['purchase'], v['questions'], v['steps']) for k, v in record['policy_conflict']['runs'].items()},
                      'query1': record['query1_fixture_defect']['construction']}))
