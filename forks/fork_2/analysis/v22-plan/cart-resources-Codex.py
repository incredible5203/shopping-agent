"""Measure the v22 combined checkout timeline with local replies.

From the private repository, save the held source and run the paired comparison.

    git show 97b8f55bf:forks/fork_2/agent.py > /tmp/held-v22.py
    python3 -I -B forks/fork_2/analysis/v22-plan/cart-resources-Codex.py /tmp/held-v22.py forks/fork_2/agent.py

Each trial starts after fixture creation. A seeded two-line cart receives a
notice, optionally a cap, a second receipt, a second gate and a terminal action.
The reference review precedes the second receipt. The two diagnostic cases
move it before the new cap to observe a separate review revision.
"""
import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from statistics import median
import time
import tracemalloc

HELD = '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
SEED = 'd5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9'
TIMED, TRACED = 9, 3
CASES = ('unchanged', 'display', 'cap_unchanged', 'cap_display', 'transfer_exact',
         'transfer_breach', 'transfer_rival', 'early_unchanged', 'early_display')


def trial(lib, agent, prices, case, trace):
    a, b, delta = prices
    first, second = lib['A'], lib['B']
    notice = lib['NOTICE']
    ep, store = lib['customer'](agent, a, [notice], ['Thank you.', 'Thank you.'], b=b)
    delta_price = delta + (case == 'transfer_breach') if case.startswith('transfer') else 0
    capped = case not in ('unchanged', 'display')
    display = not case.endswith('unchanged')
    early = case.startswith('early')
    # A fully described rival becomes cheaper only in the transfer cases.
    rival = 'p-cardigan-rival'
    alt = lib['listing'](rival, 'Cardigans', a + delta - 1, {'color': 'blue'})
    store.listings[rival] = dict(alt, title='Blue cardigan', in_stock=3 if case == 'transfer_rival' else 0)
    for product in store.listings.values():
        product['attributes']['material'] = 'wool'
        ep.absorb(product)
    assert set(store.listings) <= ep.full.keys()
    ep.request += ' Choose the cheapest qualifying cardigan.'
    ep.items[0].pick = 'cheapest'
    ep.no_credit = False
    reply = json.dumps(dict(steps=[dict(step=notice, done=True, lines=[1])], needs=[],
                            call=None, hold='', ok=True, problems=[], better=[]))
    sizes = []

    def scripted(body):
        messages = json.loads(body)['messages']
        sizes.append(sum(len(m['content'].encode('utf-8')) for m in messages))
        return reply

    lib['F']['install'](agent[1], store, scripted)
    start_step = store.step
    original = store.cart_state

    def current():
        body = original()
        if display:
            body['grand_total_cost'] = {'currency': 'USD', 'amount': body['total'] / 100}
        return body

    if trace:
        gc.collect()
        tracemalloc.start()
        base = tracemalloc.get_traced_memory()[0]
    start = time.perf_counter_ns()
    ep.carry_out([], 0, ep.roles['cart_view'], {}, ep.cart_mark(), '', False, None, False, set())
    if early:
        ep.check_cart()
    ep.gate('order')
    first_notices = len(store.messages)
    if capped:
        ep.take_note([f'For the cardigan: I can spend at most {a + delta} US cents.'])
    if not early:
        ep.check_cart()
    store.listings[first]['price'], store.listings[second]['price'] = a + delta_price, b - delta_price
    # Keep line order identical in the primary display-only control.
    store.cart_state = current
    ep.carry_out([], 0, ep.roles['cart_view'], {}, ep.cart_mark(), '', False, None, False, set())
    ep.check_cart()
    ep.gate('order')
    ep.bare_finish()
    elapsed = time.perf_counter_ns() - start
    if trace:
        peak = tracemalloc.get_traced_memory()[1] - base
        tracemalloc.stop()
    assert ep.calls == len(sizes) == len(ep.model_rows)
    assert store.step - start_step == len(store.calls) and store.calls.count('cart_show') == 2
    assert first_notices == 1 and lib['correct'](store.messages[0], a + b)
    assert ep.finished and ep.left() >= 0 and store.cart_state()['total'] == a + b
    if capped:
        assert ep.spending_limits['item 1', 'US CENTS']['cap'] == a + delta
    buy = case not in ('transfer_breach', 'transfer_rival')
    expected = ('bought', {first: 1, second: 1}) if buy else ('declined', {})
    orders = [call for call in store.calls if call.startswith('checkout')]
    result = dict(store_calls=len(store.calls), model_calls=ep.calls, prompt_bytes=sum(sizes),
                  prompts=list(zip((row['call'] for row in ep.model_rows), sizes)),
                  messages=store.messages, ending=store.ended[0],
                  expected_dispatch=store.ended == expected and orders == ([f'checkout {a+b}'] if buy else []),
                  review_passes=sum(e['kind'] == 'check' for e in ep.trace))
    return result, peak if trace else elapsed


def pair(lib, agents, prices, case):
    outcomes, times, peaks = {}, [[], []], [[], []]
    for run in range(-1, TIMED + TRACED):
        for index in ((1, 0) if run % 2 else (0, 1)):
            trace = run >= TIMED
            result, value = trial(lib, agents[index], prices, case, trace)
            assert result == outcomes.setdefault(index, result), (case, index, result)
            if run >= 0:
                (peaks if trace else times)[index].append(value)
    for index, result in outcomes.items():
        result.update(median_us=round(median(times[index]) / 1000), peak_bytes=max(peaks[index]))
    held, candidate = outcomes[0], outcomes[1]
    metrics = ('store_calls', 'model_calls', 'prompt_bytes', 'median_us', 'peak_bytes')
    diff = {k: candidate[k] - held[k] for k in metrics}
    return dict(held=held, candidate=candidate, delta=diff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('held', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    paths = (args.held.resolve(), args.candidate.resolve())
    if tuple(sha256(p.read_bytes()).hexdigest() for p in paths) != (HELD, SEED):
        parser.error('both sources must match the pinned digests')
    checks = Path(__file__).resolve().parents[2] / 'checks'
    lib = runpy.run_path(str(checks / 'v22_cart_combined_holdout.py'), run_name='lib')
    agents = [lib['F']['load'](str(path)) for path in paths]
    prices = next(p[:3] for f, p in lib['cases'](SEED, False) if f.__name__ == 'transfer')
    report = dict(held_sha256=HELD, candidate_and_seed_sha256=SEED, python=platform.python_version(),
                  first_cents=prices[0], second_cents=prices[1], shift_cents=prices[2],
                  method=[
                      'Both arms use the same local scripted replies. Two explicit carry_out reads deliver both receipts without network calls.',
                      'Store calls exclude setup. Prompt bytes sum UTF-8 message contents received by the script.',
                      'One warmup, alternating order, median of nine untraced wall times in microseconds.',
                      'Peak bytes are the maximum additional traced Python allocations in three separate trials, excluding setup. This does not measure RSS.',
                      'Deltas subtract the held arm. Timing and allocation figures vary across runs.',
                      'Transfers keep the total fixed. A cheaper rival has zero stock except in transfer_rival.',
                      'Early cases review before the cap revision. A repeated check can reuse an identical cached prompt.',
                  ])
    report['cases'] = {case: pair(lib, agents, prices, case) for case in CASES}
    print(json.dumps(report, indent=2))
    for case, row in report['cases'].items():
        candidate = row['candidate']
        assert candidate['expected_dispatch'] and len(candidate['messages']) == 1, case
        assert candidate['review_passes'] == (2 if case.startswith('early') else 1), case
        assert row['delta']['peak_bytes'] < 64 * 1024 * 1024, case


if __name__ == '__main__':
    main()
