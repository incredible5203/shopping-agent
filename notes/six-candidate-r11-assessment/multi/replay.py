"""Read-only offline R11 review replay; every fresh output stays beside this file."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
K = ROOT / 'notes/review-evidence/kevin-probes/r11-7a65782'
W = ROOT / 'notes/review-evidence/wesley-probes/round17-7a65782/multi'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory():
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    return {p: sha(ROOT / p) for p in names if p and (ROOT / p).is_file()}

def main():
    before = inventory()
    (OUT / 'tracked-before.json').write_text(json.dumps(before, indent=2) + '\n')
    scripts = [
        K / 'M0' / name for name in (
            'p01_reply_shape.py', 'p02_small_steps.py', 'p02b_two_items.py', 'p03_latency.py',
            'p04_inference_shapes.py', 'p05_r10_nominal_variants.py', 'p06_money_operand_forms.py',
            'p07_tf6_steps.py', 'p09_effect_regex.py', 'p09b_effect_e2e.py', 'p10_purchase_error.py',
            'p11_unguarded_relate.py', 'p13_env_transport.py', 'p14_blind_record_paths.py')
    ] + [
        K / 'M1' / name for name in (
            'exp1_tf6.py', 'exp2_objective.py', 'exp3_reply_shapes.py', 'exp4_r10_variants.py',
            'exp4b_r10_controls.py', 'exp5b_latency.py', 'exp6_faults.py', 'exp7_decline.py',
            'exp8_mapping.py', 'exp9_money.py', 'exp10_money_e2e.py', 'exp11_compile_strict.py',
            'exp12_steps.py')
    ] + [W / name for name in ('r17_m1_heldout_current.py', 'r17_m2_dishonest_labels.py',
                                'r17_m3_recovery.py', 'r17_m5_nominal_variants.py',
                                'r17_m6_money_recovery.py')]
    env = dict(os.environ, PYTHONPATH='/tmp/oro-private-test-deps',
               PYTHONDONTWRITEBYTECODE='1', ORO_PARITY_ARTIFACTS='0',
               ORO_PRIVATE_ROOT=str(ROOT), PROBE_RESULTS_DIR=str(OUT), MEANING_RECORD='1')
    commands = []
    for path in scripts:
        label = ('kevin-' + path.parent.name if path.parent.name in ('M0', 'M1') else 'wesley') + '-' + path.stem
        cmd = [sys.executable, '-B', str(OUT / 'safe_launch.py'), str(path)]
        started = time.monotonic()
        with (OUT / (label + '.stdout')).open('wb') as stdout, (OUT / (label + '.stderr')).open('wb') as stderr:
            result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, timeout=600)
        row = dict(command=cmd, cwd=str(ROOT), environment={k: env[k] for k in (
            'PYTHONPATH', 'PYTHONDONTWRITEBYTECODE', 'ORO_PARITY_ARTIFACTS', 'ORO_PRIVATE_ROOT',
            'PROBE_RESULTS_DIR', 'MEANING_RECORD')}, source=str(path.relative_to(ROOT)),
            script_sha256=sha(path), returncode=result.returncode,
            elapsed_seconds=round(time.monotonic()-started, 3),
            stdout=label+'.stdout', stderr=label+'.stderr')
        commands.append(row)
        (OUT / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        print(label, result.returncode, row['elapsed_seconds'], flush=True)
    after = inventory()
    (OUT / 'tracked-after.json').write_text(json.dumps(after, indent=2) + '\n')
    differences = {p: {'before': v, 'after': after.get(p)} for p, v in before.items() if after.get(p) != v}
    (OUT / 'preservation.json').write_text(json.dumps(dict(
        tracked_count=len(before), changes=differences,
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()), indent=2)+'\n')

if __name__ == '__main__':
    main()
