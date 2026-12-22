# Reproduce the fork_2 v110 review

22 December 2026 in Berlin · [Frozen source](../../agent_v110.py) · [Study design](design-Codex.md) · [Findings](review-Codex.md) · [Next decision](../../update-plan-agent-v111-Codex-2026-12-22.md)

Use isolated Python 3.12.15 with assertions enabled in `private/oro`. No new remote inference or submission is part of this review. A full historical comparison needs the existing local response archives. The [build procedure](../v110-build/README.md) documents the separate frozen checks.

## Check the archive

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v111-plan
bash "$a/v110-build/replay-Codex.sh" --check
python3 -IB "$d/decision-Codex.py"
for n in index profile routes
do
    python3 -IB "$d/$n-Codex.py" --check
done
for n in transition timing backlog repeat branches duty approval constraints scope edits delivery causes effort gates
do
    python3 -IB "$d/$n-Codex.py"
done
```

[The decision](decision-Codex.json) pins the frozen commit, generated alternatives and evidence files. Use the inventory tables for static field readers and writers. The dynamic profile only covers observed paths. The original deck order is necessary for linked items. Serializing a dictionary with sorted keys is suitable for equality checks but can change the order in which a shop is called.

## Repeat the experiments in a disposable checkout

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v111-plan
u=$(mktemp -d)
mkdir "$u/repeat"
python3 -IB "$d/trials-Codex.py" "$u"
python3 -IB "$d/profile-Codex.py"
python3 -IB "$d/profile-Codex.py" --repeat "$u/repeat"
python3 -IB "$d/repeat-Codex.py" "$u/repeat" --capture
for n in index ledger first routes
do
    python3 -IB "$d/$n-Codex.py"
done
for n in transition timing backlog
do
    python3 -IB "$d/$n-Codex.py" --capture
done
python3 -IB "$d/revisions-Codex.py" pilot "$u" base110 compact short loose protected ceiling intent duty compound unpriced text guard together allrules
python3 -IB "$d/revisions-Codex.py" combined "$u" base110 compact protected ceiling compound intent duty text together allrules guard
python3 -IB "$d/products-Codex.py" "$u" --capture
python3 -IB "$d/approval-Codex.py" "$u" base110 compact ceiling intent duty guard together allrules
for n in constraints scope duty edits delivery causes effort
do
    python3 -IB "$d/$n-Codex.py" "$u"
done
for n in branches full screen contracts
do
    python3 -IB "$d/$n-Codex.py" "$u" guard
done
python3 -IB "$a/v59-build/team-Codex.py" "$u/arms/guard.py" "$u/public" > "$u/team.txt"
python3 -IB "$a/v71-plan/peer-Codex.py" "$u/features" "$u/arms/guard.py" > "$u/build.json"
python3 -IB "$d/compat-Codex.py" "$u" ../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$d/gates-Codex.py" "$u" --capture
python3 -IB "$d/decision-Codex.py" --capture
```

Capture operations overwrite evidence in the disposable checkout. Compare inputs, per-visit observations, effects, attempt counts and independent checks before comparing CPU measurements. Peer counts can change as new local versions appear. The pilot and complete product deck overlap. The approval, constraint and seller panels have distinct oracles.
