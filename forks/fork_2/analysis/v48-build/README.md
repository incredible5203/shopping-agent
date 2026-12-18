# Verify fork_2 v48

December 18, 2026 in Berlin · [Approved plan](../../update-plan-agent-v48-Codex-2026-12-18.md) · [Implementation](../../build-log-agent-v48-Codex.md) · [Results](audit-Codex.json) · [Plan records](../v48-plan/README.md)

The [installation audit](audit-Codex.py) reconstructs the approved source from immutable v47. It verifies the 2,000-byte layout change, 1,278 signatures, two changed method bodies, selected source hash and 44 files in the planning commit. It also checks the [development build](development-Codex.json), [comparison inputs](corpus-Codex.json) and [local gates](gates-Codex.json). The installed distribution was copied into the selected slot after an exact byte comparison. The [regression runner](regression-Codex.sh) reproduces 19 reports. The nine other plan reports cover the separate scratch build and previous alternative designs. Their files are checked against the plan commit. They are outside the installed comparison.

## Independent stores

The [dispatch study](independent-Codex.py) runs 39 conversations against a vase, coaster and tray in a fixed local basket. Each conversation is exercised with one to three products, a tight horizon and a 21-step horizon, direct and normal checkout, and empty and prefilled baskets. A basket that is locked from the outset gets only the empty setup. The fee is 57 cents plus 14 cents per item. The price tests include both the exact ceiling and one cent below the payable amount. The store checks every dispatched write, quantity, message, receipt, charge and terminal action. This isolates authorization from product matching. For [all records](independent-Codex.json), overlay `changes` on `base` to reconstruct v48.

| Initial basket | Cases | v47 clean | v48 clean | v48 unauthorized payments | v48 forbidden edits | v48 missed orders |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Empty | 468 | 240 | 408 | 48 | 24 | 12 |
| Prefilled | 456 | 240 | 396 | 48 | 0 | 12 |
| All | 924 | 480 | 804 | 96 | 24 | 24 |

Each product count moves from 160 to 268 clean histories out of 308. Both versions complete the same 480 authorized purchases. The number of contacts stays at 1,572 and operations fall from 4,344 to 4,248. No model requests are made. There are 324 newly clean histories, zero lost successes and zero new errors. Of 444 changed rows, some contain a different intermediate state and the same public outcome. The 24 prohibited edits also include unauthorized payment. They cannot be counted twice.

The [optional contact study](entry-Codex.py) drives `agent_main` with a separate scripted teapot store at 10, 15 and 23 steps. Each case runs with and without observation hooks and must give the same public actions. A valid fallback can buy the cheaper plum teapot for 1,287 cents including shipping. The customer may retract a condition, quote it, make an exception or answer successfully. The [entry records](entry-Codex.json) improve from 15 to 27 clean histories out of 33 with all 15 legitimate purchases retained. The 12 corrections avoid 24 writes and 12 checkouts. Messages stay at 33, shop calls fall from 220 to 176 and simulated model calls from 429 to 333. Mock cost falls from $0.16302 to $0.12654. The six remaining failures concern additional context or a different phrasing of the contingency. The existing refusal tool can give a generic product explanation even when a failed contact caused termination. The checks measure behavior. They do not grade the explanation.

The [delay cross-check](delay-Codex.py) holds the failure condition constant and varies two order questions, three answers, one or three items, initial cart, route and horizon. The [96 outcomes](delay-Codex.json) improve from zero to 64 clean. Both questions preserve `stop` after “Not yet.” and “Wait.”. Both lose it after “Not now.” in all 32 such paths. The original short denial test handles the first two answers. The fallback clears the incoming stop on the third. The new post-grant rule requires an open incoming mandate. A later blanket hold would still allow edits. This test overlaps the independent histories and is reported separately.

## Check the immutable snapshot

Run with Python 3.12 from `private/oro`. No model credentials or network access are required. The deliberate release attempt must fail.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v48-build
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
for n in independent entry delay; do
    python3 -IB "$B/$n-Codex.py" "$F/agent_v48.py" | cmp - "$B/$n-Codex.json"
done
if python3 -IB "$B/audit-Codex.py" --frozen --release >/dev/null; then exit 1; fi
```

## Recheck the installed version

Use a checkout containing the v48 working source and distribution. The builder writes the distribution and measures the available inventory. Full evidence requires the same Git objects and local archives described in the [plan guide](../v48-plan/README.md). If other forks have moved, inspect any differences in the builder and corpus reports before comparing.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v48-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$B/regression-Codex.sh" "$N"
python3 -IB "$B/independent-Codex.py" "$F/dist/agent.py" > "$N/store.json"
for n in entry delay; do python3 -IB "$B/$n-Codex.py" "$F/dist/agent.py" > "$N/$n.json"; done
python3 -IB "$B/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$B/audit-Codex.py" --work "$N" | cmp - "$B/audit-Codex.json"
```
