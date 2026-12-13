"""F1-B, independent.
Part 1: re-attribution. Line A has 'upper: faux leather' (F1 clears 'material: leather') and no colour (silent on
'color: brown' in both versions). B states both. Which need does each version log a silent_search on?
Part 2: a variant where B is reachable only by the value of the first need (v13's query) and not by the second
(v14's query); B unread. Does the re-attributed search change the outcome?
Part 3: the model review. judged_check is replaced on the instance by a stub that records the call, the cart and the
prompt, and returns {'ok': True}. In which checkout call does each version reach the review, on which cart, and does
the prompt carry A's misleading fact?
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1-verify')
import vlib as V

ALL = V.load_all()
A, B = 'p-a00000000001', 'p-b00000000002'


def part1():
    print('PART 1: two needs on one line')
    for ver in ('v13', 'v14'):
        m, c = ALL[ver]
        recs = {A: V.rec(A, 'boot classic', 'Boots', 50, {'upper': 'faux leather', 'sole': 'rubber'}),
                B: V.rec(B, 'boot everyday', 'Boots', 60, {'material': 'leather', 'color': 'brown', 'sole': 'rubber'})}
        ep, shop = V.make(m, c, recs, [('boot', 'Boots', 1, ['material: leather', 'color: brown'])], {A: 1}, seen=[A, B])
        out = V.checkout(ep, shop)
        print(f'   {ver}: silent_on material={ep.__class__.silent_on(ep, A, "material: leather") if False else "n/a"} events={out["events"]} searches={out["searches"]} -> {out["ended"]} {out["bought"]}')
        print(f'        replies={out["replies"][:2]}')


def part2():
    print('PART 2: B unread, reachable by "leather" but not by "brown" (B colour stated as "chestnut")')
    for need2 in ('color: chestnut',):
        for ver in ('v13', 'v14'):
            m, c = ALL[ver]
            recs = {A: V.rec(A, 'boot classic', 'Boots', 50, {'upper': 'faux leather', 'sole': 'rubber'}),
                    B: V.rec(B, 'Hiker pro', 'Boots', 60, {'material': 'leather', 'color': 'chestnut', 'sole': 'rubber'}),
                    'p-c00000000003': V.rec('p-c00000000003', 'Trail chestnut', 'Boots', 55, {'color': 'chestnut', 'sole': 'rubber'})}
            ep, shop = V.make(m, c, recs, [('boot', 'Boots', 1, ['material: leather', need2])], {A: 1}, seen=[A])
            out = V.checkout(ep, shop)
            print(f'   {ver}: events={out["events"]} searches={out["searches"]} -> {out["ended"]} {out["bought"]}')
            print(f'        replies={out["replies"][:2]}')


def part3():
    print('PART 3: which cart the model review sees, and when')
    for ver in ('v13', 'v14'):
        m, c = ALL[ver]
        recs = {A: V.rec(A, 'jacket classic', 'Rain Jackets', 50, {'specs': 'Waterproof: No', 'material': 'nylon'}),
                B: V.rec(B, 'jacket everyday', 'Rain Jackets', 60, {'water resistance': 'waterproof', 'material': 'nylon'})}
        ep, shop = V.make(m, c, recs, [('jacket', 'Rain Jackets', 1, ['water resistance: waterproof'])], {A: 1}, seen=[A, B])
        log = []
        calls = [0]

        def stub(limit, lead, prompt, _ep=ep):
            log.append({'checkout_call': calls[0], 'cart': _ep.cart_ids(), 'prompt_has_Waterproof_No': 'Waterproof: No' in prompt})
            return {'ok': True}
        ep.judged_check = stub
        replies = []
        for t in range(4):
            if shop.ended:
                break
            calls[0] = t + 1
            replies.append(str(ep.call_reply([V.CHECKOUT], 0, dict(V.CHECKOUT, id=f'k{t}'), {}))[:120].replace('\n', ' | '))
        print(f'   {ver}: review calls={log} ended={shop.ended} replies={replies}')


part1()
part2()
part3()
