"""Reproduce the v24 offline checks. Run from private/oro, with a scratch output directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--workers", type=int, default=3)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
fork = Path("forks/fork_2")
here = Path(__file__).parent
checks = fork / "checks"
review = fork / "analysis/v23-review"
prior = fork / "analysis/v23-build"
pin = sha256(args.source.read_bytes()).hexdigest()
jobs = {}


def add(name, script, *options):
    assert name not in jobs
    jobs[name] = [script, *options]


for name in ("v23_choice v23_consent v23_review v23_routes v22_cart_amount_repair "
             "v22_cart_consent_repair v22_cart_count_views v22_cart_dispatch_repair "
             "v22_basket v22_checkout v22_mutation_quotes v22_refusal_store "
             "v22_refresh_correction v22_spending_correction v22_checkout_holdout "
             "process_steps finish_rule silent_search caps budgets").split():
    add(name, checks / (name + ".py"), args.source)
for name in ("v22_cart_judge_repair", "v22_checkout_judge"):
    add(name, checks / (name + ".py"), "-q")
add("v23_receipts", checks / "v23_receipts.py")
add("receipt_checks", here / "receipt_checks.py")
for name in ("recovery write_matrix consent_edges more_cases guard_reviews review_ambiguity "
             "exclusions_extra privacy binding_audit").split():
    add(name, here / (name + ".py"), args.source)
for name in ("assignment_tests", "monetary_edges"):
    add(name, here / (name + ".py"), args.source, "--check")
for name in ("impact", "early", "choice_envelopes"):
    add(name, review / (name + ".py"), args.source, "--check")
add("focused", fork / "analysis/v22-plan/followup-probes-Codex.py", args.source,
    "--v23-judge", "--check")
previous = sha256((fork / "agent_v23.py").read_bytes()).hexdigest()
opened = "74a8fecedcbd7609acb22c81a575237d0397cfc1f159d4582c28b6e3c494de1d"
for seed in (opened, previous, pin):
    add("v23_holdout_" + seed[:10], checks / "v23_holdout.py", args.source, "--seed", seed)
seeds = [row["seed"] for row in json.loads((prior / "seeds-Codex.json").read_text()) if row["regression"]]
assert len(seeds) == 6
for seed in [*seeds, pin]:
    add("v22_combined_" + seed[:10], checks / "v22_cart_combined_holdout.py", args.source,
        "--seed-sha256", seed, "--extras", *(["--regression"] if seed != pin else []))

# Some historical scripts return zero with printed failures. Preserve the totals separately.
history = ("v21_cases", "interview", "approval_proof", "review_v10_cases", "purchase_validation")
for name in history:
    add(name, checks / (name + ".py"), args.source)


def execute(name):
    result = subprocess.run([sys.executable, "-IB", *jobs[name]], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=600)
    (args.out / (name + ".log")).write_bytes(result.stdout)
    lines = result.stdout.decode().splitlines()
    return dict(name=name, exit=result.returncode, historical=name in history,
                last_line=lines[-1][:650] if lines else "",
                reported=[line[:140] for line in lines if line.startswith(("BAD ", "FAIL "))])


with ThreadPoolExecutor(args.workers) as pool:
    rows = list(pool.map(execute, jobs))
assert sha256(args.source.read_bytes()).hexdigest() == pin
print(json.dumps(dict(source=pin, checks=rows), indent=2))
if any((r["exit"] or r["reported"]) and not r["historical"] for r in rows):
    raise SystemExit(1)
