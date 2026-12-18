"""Render the verified results without calling an inference provider."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def rate(r):
    return f"{r['passed']}/{r['n']} ({r['percent']:.2f}%)"

def paired(splits):
    rows = ['| Group | Frozen v5 | Frozen v10 | Change in points | Gains | Losses |',
            '|---|---:|---:|---:|---:|---:|']
    for label, s in splits.items():
        rows.append(f"| {label} | {rate(s['v5'])} | {rate(s['v10'])} | {s['delta_pp']:+.2f} | {s['gains']} | {s['losses']} |")
    return '\n'.join(rows)

def render(s):
    totals = s['overall']
    a,b = totals['v5'],totals['v10']
    av,bv = a['verdicts'], b['verdicts']
    comparison = []
    for key in sorted(av.keys() | bv.keys()):
        x,y = av.get(key,0),bv.get(key,0)
        comparison.append(f"| {key.replace('_',' ')} | {x} | {y} | {y-x:+d} |")
    wording = s['by_wording']
    outcomes = s['false_decline_details']
    attempted = outcomes['last_cart']
    hypotheticals = outcomes['hypothetical_order']
    ready = hypotheticals.get('correct_order',0)
    modes = outcomes['passing_if_ordered_by_mode']
    bills = s['billing']
    projection = s['projection']
    requests = [f"| {name} | {entry['requests']:,} | {entry['reported_usd']} | {entry['without_cost']} |"
                for name,entry in s['models'].items()]
    exceptions = s['provider_exceptions']
    exception_text = ' '.join(
        f"Request {e['call']} on `{e['task']}` returned HTTP {e['http']}. "
        f"The agent made {e['later_requests']} more requests in that episode. "
        f"The final verdict was {e['final_verdict'].replace('_',' ')}. "
        for e in exceptions)
    authorizations = ('approve','basket_ask')
    approval_total = sum(s['by_mode'][m]['v10']['n'] for m in authorizations)
    approval_pass = sum(s['by_mode'][m]['v10']['passed'] for m in authorizations)
    approved_fit = sum(modes.get(m,0) for m in authorizations)
    old_mismatch = s['transitions']['item_or_quantity']
    lines = {k+' requested line'+('' if k=='1' else 's'):r for k,r in s['by_lines'].items()}
    tables = [paired(s['by_race']),paired(wording),paired(s['by_mode']),paired(lines)]
    counts = lambda d: ', '.join(f"{key.replace('_',' ')} {value}" for key,value in d.items()) or 'none'
    return f"""# fork_5 v10 · Paid evaluation on 540 matched tasks

18 December 2026 · [Frozen source](../../agent_v10.py) · [Frozen record](../../agent_v10.json) · [Earlier v5 results](../../../../notes/race52-57-simulation-Codex/results-Codex.md) · [Metrics](results.json) · [Task pairs](paired.csv) · [Evidence](evidence.json.xz)

**The frozen v10 agent passed {rate(b)}.** The previous v5 result was {rate(a)}. The difference is {totals['delta_pp']:+.2f} percentage points. V10 gained {totals['gains']} previously failed tasks and lost {totals['losses']} previously passed tasks. The agent made {b['requests']:,} inference calls. OpenRouter reported ${bills['reported_usd']} in charges.

The [same local panel](../../../../notes/race52-57-simulation-Codex/README-Codex.md) uses public product observations from races 52–57. The 540 requests, store rules, shopper and grader were authored locally. The previous paid results informed development. This is a repeat measurement on known tasks. The private competition prompts, official grader and live race conditions are unavailable. Model responses, timing and concurrency can also vary between runs. The comparison spans five updates and cannot identify the effect of v10 alone.

## Outcomes and changes

| Primary verdict | v5 | v10 | Difference |
|---|---:|---:|---:|
{chr(10).join(comparison)}

There were {b['wrong_order']} unsuccessful purchases, {b['no_shop_action']} episodes without a shop action, {b['errors']} uncaught agent errors and {b['crash_events']} recorded crashes. All 540 assigned tasks count. The local grader gives one point for a minimum-cost eligible order that meets the quantity, question and consent rules, or for correctly refusing an unaffordable order. Partial orders receive no credit. Each episode has up to 55 steps and three shopper messages.

The largest gain came from the {av['unfinished']} tasks that v5 left unfinished. V10 passed {wording['observed']['gains']} of them. All {av['item_or_quantity']} earlier item or quantity errors became refusals. Of these, {old_mismatch['correct_decline']} were correct and {old_mismatch['false_decline']} missed a valid order.

### Refusals with an affordable option

Of {bv.get('false_decline',0)} false declines, {attempted.get('cart_present',0)} ended with a nonempty basket, {attempted.get('empty_after_edit_attempt',0)} ended with an empty basket after an attempted edit and {attempted.get('no_edit_attempt',0)} had no attempted edit. The [offline check](verify.py) held the final cart, question, consent and message state fixed and asked the same grader how it would score an order. It did not issue another action or add credit.

- The grader would accept {ready} of those nonempty baskets. Their modes were {counts(modes)}.
- The first failure recorded for each remaining basket was one of the following ({counts({k:v for k,v in hypotheticals.items() if k!='correct_order'})}).

**Approval is the largest remaining failure group.** V10 passed {approval_pass} of the {approval_total} tasks requiring checkout consent. Of these, {approved_fit} had a basket and consent state the local grader would have accepted. They account for {approved_fit} of the {ready} passing hypothetical orders. This check identifies where to review the last decision. It does not show that the buyer had the same evidence as the grader, that an approval was safely reusable, or that a new order would succeed.

## Matched groups

Each gain or loss concerns the same task under both versions. Every table is a different partition of the same 540 tasks. The race numbers describe the source of the simulated product observations.

{tables[0]}

The observed terminal descriptions accompanied {wording['observed']['v5']['no_shop_action']} no-action episodes in v5 and {wording['observed']['v10']['no_shop_action']} in v10. The plain descriptions accompanied {wording['plain']['v5']['no_shop_action']} and {wording['plain']['v10']['no_shop_action']}, respectively. The two wording groups contain different tasks. Each mode contains 45 of each wording.

{tables[1]}

{tables[2]}

{tables[3]}

## Billing and limits

The [runner](evaluate.py) verified the Git bytes of `{s['freeze']}` and source digest `{s['sha256']}`. It used the original agent entrypoint, fresh modules and the earlier proxy and simulation. The first two paid episodes were retained. The rest were scheduled with up to 60 workers. There was one paid attempt per task. The harness reserved estimated costs before calls against a ${s['cap']:.2f} total limit. Only inference used the paid service. No real purchase or competition submission occurred.

| Configured model | Requests | Reported USD | No reported cost |
|---|---:|---:|---:|
{chr(10).join(requests)}

The provider returned HTTP 200 on {bills['statuses']['200']:,} calls. {exception_text.strip()} The episode stayed in the denominator. The proxy accounts for an HTTP error without reported cost at zero. The result does not establish whether the error caused the refusal.

The ledger includes ${bills['unconfirmed_usd']} of unconfirmed reservations. The mean accounted amount per task was ${b['mean_usd']}. The maximum was ${b['max_usd']}. Of 540 tasks, {b['over_agent_ceiling']} exceeded the agent's $0.048855 internal spend threshold on this accounting. The [metrics](results.json) include the ten highest-cost episodes.

Adding an assumed ${projection['assumed_shopper_per_episode_usd']} per task for the validator gives ${projection['qualifying_usd']} for 30 tasks and ${projection['race_usd']} for 90 at the observed mean. These projections depend on the task mix and assumed shopper cost. The simulated shopper made no paid calls. Neither projected amount is part of the actual bill.

## Verification

The [verifier](verify.py) checks the source, shop scripts, assignment, unique episode coverage and provider ledger. It replays every recorded action of both versions, reconciles each episode's calls and charges and reproduces the JSON and CSV. The evidence omits credentials, model responses and inference prompts. The local action history includes the simulated shopper contacts. Both commands below run offline from the private checkout.

```sh
python3 -IB forks/fork_5/analysis/v10-paid/verify.py
python3 -IB forks/fork_5/analysis/v10-paid/report.py
```
"""

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    output = render(json.loads((HERE/'results.json').read_bytes()))
    target = HERE/'README.md'
    if args.write:
        target.write_text(output)
    elif target.read_text() != output:
        raise SystemExit('Report differs from the verified results')
    print('Report matches the paid metrics')
