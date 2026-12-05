"""Run an inspected published SINGLE probe without changing its original bytes.

Kevin's lib.load_old writes old source next to itself. Redirect only that SCR
output to this assessment's own per-probe controls directory before execution.
No test/action/meaning assertion is changed.
"""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ORIGINAL = ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes'
probe = sys.argv[1]
assert probe in {'p_public_tf6', 'p_s1_read_order', 'p_paths', 'p_wording', 'p_txn', 'p_facts', 'p_facts2', 'p_failed_observe', 'p_empty_cart', 'p_quote_role', 'p_envelope2', 'p_optional', 'p_range', 'p_money_safety'}
sys.path[:0] = [str(ORIGINAL), str(ROOT/'tests'), str(ROOT.parents[1]/'public/oro')]
import lib
lib.SCR = HERE/'controls'/probe
lib.SCR.mkdir(parents=True, exist_ok=True)
runpy.run_path(str(ORIGINAL/(probe+'.py')), run_name='__main__')
