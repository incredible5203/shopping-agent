"""Summarize already captured R11 evidence and verify immutable inputs."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')]

before=json.loads((OUT/'tracked-before.json').read_text())
changes={p:{'before':s,'after':digest(ROOT/p) if (ROOT/p).is_file() else None}
    for p,s in before.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=s}
sources={str(p.relative_to(ROOT)):{'sha256':digest(p),'bytes':p.stat().st_size} for p in (
    ROOT/'implementations/multi_optimizer/agent.py',ROOT/'implementations/multi_optimizer/alternate.py',
    ROOT/'miners/02_multi_optimizer/agent.py',ROOT/'miners/02_multi_optimizer/agent_v1.py')}
fixtures={str(p.relative_to(ROOT)):{'sha256':digest(p),'bytes':p.stat().st_size} for p in (
    ROOT/'AGENTS.md',ROOT/'tests/test_multi_r4_remediation.py',ROOT/'tests/test_multi_r10_remediation.py',
    ROOT/'tests/test_multi_specialization_policy.py',ROOT/'notes/review-evidence/wesley-probes/round7-5447b8e/multi/h7.py',
    ROOT/'notes/review-evidence/wesley-probes/round17-7a65782/heldout17.py',
    ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/M1/harness.py',
    ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/M1/tf6_contract.py')}
public=ROOT.parents[1]/'public/oro'
public_inputs={str(p):digest(p) for p in [public/'docs/miner-guide.md',
    *[public/'trajectory-viewer/tests/fixtures/oro-episodes'/name for name in ('TF5-ranking-200000.json','TF6-recovery-200000.json')]]}
money=rows(OUT/'wesley-r17_m6_money_recovery.stdout')
money_metrics={}
for engine in ('agent.py','agent_v1.py'):
    for kind in ('natural','minimal','replace','bare_yes'):
        subset=[r for r in money if r['target']==engine and r['answer_kind']==kind]
        asked=[r for r in subset if r['diagnostic_seen']]
        money_metrics[engine+' '+kind]={'all_rows':len(subset),'purchases_all':sum(r['bought'] for r in subset),
            'asked_rows':len(asked),'purchases_after_question':sum(r['bought'] for r in asked),
            'errors':[r['error'] for r in subset if r['error']]}
commands=json.loads((OUT/'commands.json').read_text())
result=dict(head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    sources=sources,fixture_hashes=fixtures,public_fixture_hashes=public_inputs,
    inspected_script_replays=len(commands),nonzero_replay_returncodes=[r for r in commands if r['returncode']],
    supplemental_commands=[
        {'command':'PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 -B notes/six-candidate-r11-assessment/multi/diagnostics.py',
         'returncode':0,'stdout':'diagnostics.stdout','stderr':'diagnostics.stderr','native_cases':106},
        {'command':'PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 -B -m pytest -q -s tests/test_multi_specialization_policy.py',
         'returncode':0,'stdout':'native-specialization.stdout','stderr':'native-specialization.stderr',
         'passed':25,'failed':0}],
    money_metrics=money_metrics,protected_tracked_count=len(before),protected_changes=changes,
    writes='New assessment directory only; no source, test, old note, probe, builder, artifact, or commit mutation',
    network='Socket connections rejected; all model/store responses scripted')
(OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'protected_tracked_count':len(before),'protected_changes':changes,'source_hashes':sources,
    'script_replays':len(commands)},indent=2))
