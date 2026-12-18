"""Evaluate the frozen v10 once on the same assigned shops as v5. Default mode is offline."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PANEL = ROOT/'notes/race52-57-simulation-Codex'
sys.path.insert(0, str(PANEL))
import run as runner
from build import digest, encode

LABEL = 'f5v10'
FREEZE = 'd20db094296cec16b0109424dd8697887fd7b742'
BUILD = 'e4ed20c7c3f9eca699ef716888e512b060a004ff'
PIN = 'a440004065b50b7faa932db829fe39ca3614fa04133a2944739f34ad266703d7'
VERSION = 'forks/fork_5/agent_v10.py'
PANEL_COMMIT = 'a95c66982'
LIMIT = 15.0
WORKERS = 60
MODELS = {'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'}
OUT = ROOT.parents[1]/'local-runs/fork_5-v10-2026-12-18'
SCRIPTS = [PANEL/n for n in ('run.py','shop.py','build.py','audit.py')] + [
    Path(runner.pe.__file__), ROOT/'tests/r16_live_worlds.py', ROOT/'tests/r20_replica_world.py']

def git(rev, path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def stage():
    assert __debug__ and runner.ROOT == ROOT
    assert runner.pe.OPENROUTER == 'https://openrouter.ai/api/v1/chat/completions'
    assert MODELS <= runner.pe.r16.APPROVED
    for path in SCRIPTS + [PANEL/'cases.jsonl.xz', PANEL/'evidence.json.xz']:
        assert git(PANEL_COMMIT,path) == path.read_bytes(),path
    meta = (ROOT/VERSION).with_suffix('.json')
    assert git(FREEZE,meta) == meta.read_bytes()
    record = json.loads(meta.read_bytes())
    assert record['build_commit'] == BUILD and record['version'] == 10
    assert record['artifact'] == dict(bytes=852898,sha256=PIN)
    assert git(BUILD,ROOT/'forks/fork_5/dist/agent.py') == (ROOT/VERSION).read_bytes()
    runner.PINS = {LABEL:(VERSION,PIN)}
    runner.REVISION = FREEZE
    code = runner.stage()[LABEL]
    cases = runner.schedule()
    assert len(cases) == len({c['task'] for c in cases}) == 540
    assert sum(c['wording']=='plain' for c in cases) == 270
    return code,cases

def inputs(cases):
    return dict(commit=FREEZE,build=BUILD,label=LABEL,version=VERSION,sha256=PIN,
                cases_sha256=runner.FROZEN,assignment_sha256=sha256(encode(cases)).hexdigest(),
                tasks=[c['task'] for c in cases],wording=[c['wording'] for c in cases],
                hashes={str(p.relative_to(ROOT)):digest(p) for p in SCRIPTS+[HERE/'evaluate.py']})

class EvaluationProxy(runner.Proxy):
    def _inference(self, json_data):
        assert json_data.get('model') in MODELS
        return super()._inference(json_data)

    def _record(self, row):
        super()._record(row)
        with self.budget.lock:
            if row.get('status') == 200 and row.get('cost_reported'):
                self.budget.success += 1
                self.budget.failures = 0
            else:
                self.budget.failures += 1
            if row.get('status') in (401,403) or self.budget.failures >= 20 or row.get('capped'):
                self.budget.stop.set()

def run(paid):
    os.umask(0o077)
    code, schedule = stage()
    cases = schedule if paid else schedule[:2]
    base = OUT if paid else OUT.with_name(OUT.name+'-dry')
    assert ROOT not in base.parents and not base.exists()
    key = None
    if paid:
        key = Path.home().joinpath('.oro-openrouter-key').read_text().strip()
        if not runner.pe.KEY_PATTERN.fullmatch(key):
            raise SystemExit('Invalid evaluation configuration')
    budget = runner.pe.Budget(LIMIT,160)
    budget.success = budget.failures = 0
    budget.stop = threading.Event()
    runner.Proxy = EvaluationProxy
    base.mkdir(mode=0o700)
    (base/'actions').mkdir(mode=0o700)
    plan = dict(**inputs(cases),start=runner.now(),paid=paid,cap=LIMIT,workers=WORKERS,per_episode=160)
    (base/'plan.json').write_bytes(encode(plan))
    print('Scheduled',len(cases),LABEL,runner.now(),'paid',paid,'limit',LIMIT,flush=True)
    completed = 0
    def one(case):
        if budget.stop.is_set():
            return None
        return runner.run_one(LABEL,code,case,base,budget,key)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for batch in (cases[:2],cases[2:]):
            if not batch or budget.stop.is_set():
                break
            for job in as_completed([pool.submit(one,c) for c in batch]):
                row = job.result()
                if row is not None:
                    completed += 1
                    if completed in (1,2,len(cases)) or completed % 18 == 0:
                        print(runner.now(),completed,'charged',round(budget.spent,7),
                              'calls',budget.calls,'refused',budget.refused,flush=True)
            if not budget.success or not completed:
                budget.stop.set()
    assert abs(budget.reserved)<1e-6 and 0 <= budget.spent <= LIMIT
    settled = dict(end=runner.now(),total=budget.spent,calls=budget.calls,refused=budget.refused,
                   completed=completed,reported_success=budget.success,stopped=budget.stop.is_set())
    (base/'settled.json').write_bytes(encode(settled))
    print(settled,flush=True)
    if completed != len(cases) or budget.stop.is_set():
        raise SystemExit('Stopped with a partial ledger')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paid',action='store_true')
    if not __debug__:
        parser.error('Assertions must be enabled')
    run(parser.parse_args().paid)
