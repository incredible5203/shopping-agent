"""Which clause of v12's ruled_out fires (mirrors agent_v12.py ruled_out, lines 12054-12100, using the agent's own helpers)."""
import re
def clause_of(ep, ident, number, read=True, loose=False, M=None):



    if ident not in ep.full or not ep.buyable(ident) or ep.price_of(ident) is None:
        return ('state: not read/priced/buyable', '')
    price = ep.price_of(ident) or 0.0
    record = ep.full.get(ident) or {}
    keys = set(record) | set(M._fact_block(record) or {})
    for owner, need in ep.needs_now():
        if owner != number: continue
        cap = ep.price_limit(need)
        if cap is not None:
            if price > cap + 1e-09: return ('price cap', need)
            continue
        prop, _, value = need.partition(':')
        wanted, excluded = M._need_parts(value)
        prop, value = (prop.strip(), M._bare_value(value).strip())
        if need in ep.ref_values:
            if ep.negated_ref(need) and ep.states_value(ident, prop, ep.ref_values[need]): return ('reference', need)
            continue
        if wanted and excluded:
            if ep.excluded_held(ident, prop, wanted, excluded): return ('excluded value held', need)
            value = M._bare_value(wanted).strip()
        elif re.match(M.NEAR_NEGATED, value, re.I):
            barred = re.sub(M.NEAR_NEGATED, '', value, count=1, flags=re.I).strip()
            if barred and ep.states_value(ident, prop, barred): return ('negated value held', need)
            if prop and ep.shelf_states(number, prop) and not any(M._names(M._spelled(prop), M._spelled(k)) for k in keys): return ('KEY-ABSENT (negated need)', need)
            continue
        reach = M._reach_bound(value)
        if reach is not None:
            state = M._reach_state(reach[0], reach[1], ep.own_values(ident, prop))
            if state is False: return ('numeric bound contradicted', need)
            if state is True: continue
        if prop and ep.shelf_states(number, prop) and not any(M._names(M._spelled(prop), M._spelled(k)) for k in keys) and not ep.held_under_twin(ident, prop, value, number):
            return ('KEY-ABSENT', need)
        own = ep.own_values(ident, prop)
        if own and value and not any(M._near_holds(value, v, M._ignored(prop)) for v in own) and ep.shelf_says(number, prop, value):
            return ('OWN-VALUE differs', need)
    gap = ep.near_need(ident, number, True, read, loose)
    return ('near_need shelf words', gap[0]) if gap else ('', '')
