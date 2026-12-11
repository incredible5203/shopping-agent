"""I5's measurement (`forks/fork_2/checks/lead_allocation.py`) rerun with the qualifying decoys drawn per episode.

The builder's measurement fixes each measured name as a decoy or not by a majority of the record's votes
(`SubjectShopper._decoy`). The record shows the same name blocking in some episodes and passing in others: wifi
standard before network blocks 9 of 16. With `--draw`, a measured name is a decoy in each seed with the share of
episodes the record shows it blocking, drawn per task, name and seed. An unmeasured name keeps the builder's rule. The
practice world keeps its own fixed subject list.

The arms, seeds, recorded plans and every other part are the builder's check, unchanged.

Usage: python3 -I alloc_robustness.py [--draw] -- AGENT_PATH PRACTICE_PACK RESULTS_JSONL [...] [--seeds N] [--arms ...]
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
args = sys.argv[1:]
draw = '--draw' in args[:args.index('--')] if '--' in args else False
rest = args[args.index('--') + 1:] if '--' in args else args
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

if draw:
    def _decoy(self, name):
        vote = self.decoy_votes.get(name)
        if vote and (vote['block'] + vote['pass']):
            share = vote['block'] / (vote['block'] + vote['pass'])
            return RW._unit_draw('decoy-share', self.task.get('task_id', ''), name, self.seed) < share
        return RW._unit_draw('decoy', self.task.get('task_id', ''), name, self.seed) < self.block_share
    RW.SubjectShopper._decoy = _decoy

sys.argv = [str(ROOT / 'forks/fork_2/checks/lead_allocation.py')] + rest
print('decoys:', 'drawn per seed by the record share' if draw else 'the builder\'s majority rule', flush=True)
runpy.run_path(sys.argv[0], run_name='__main__')
