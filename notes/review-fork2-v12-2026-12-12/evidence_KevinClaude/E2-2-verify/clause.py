"""Mirror of v12 CartFill.ruled_out (agent_v12.py:12054-12099) that reports WHICH line returns. Uses v12's own helpers."""
import re
def clause_of(ep, m, ident, number, read=True, loose=False):
    if ident not in ep.full or not ep.buyable(ident) or ep.price_of(ident) is None:
        return ('12056 state', '')
    price = ep.price_of(ident) or 0.0
    record = ep.full.get(ident) or {}
    keys = set(record) | set(m._fact_block(record) or {})
    for owner, need in ep.needs_now():
        if owner != number:
            continue
        cap = ep.price_limit(need)
        if cap is not None:
            if price > cap + 1e-09:
                return ('12066 price cap', need)
            continue
        prop, _, value = need.partition(':')
        wanted, excluded = m._need_parts(value)
        prop, value = (prop.strip(), m._bare_value(value).strip())
        if need in ep.ref_values:
            if ep.negated_ref(need) and ep.states_value(ident, prop, ep.ref_values[need]):
                return ('12073 negated ref', need)
            continue
        if wanted and excluded:
            if ep.excluded_held(ident, prop, wanted, excluded):
                return ('12077 excluded held', need)
            value = m._bare_value(wanted).strip()
        elif re.match(m.NEAR_NEGATED, value, re.I):
            barred = re.sub(m.NEAR_NEGATED, '', value, count=1, flags=re.I).strip()
            if barred and ep.states_value(ident, prop, barred):
                return ('12082 negated value stated', need)
            if prop and ep.shelf_states(number, prop) and (not any((m._names(m._spelled(prop), m._spelled(k)) for k in keys))):
                return ('12083 KEY-ABSENT (negated)', need)
            continue
        reach = m._reach_bound(value)
        if reach is not None:
            state = m._reach_state(reach[0], reach[1], ep.own_values(ident, prop))
            if state is False:
                return ('12090 reach', need)
            if state is True:
                continue
        if prop and ep.shelf_states(number, prop) and (not any((m._names(m._spelled(prop), m._spelled(k)) for k in keys))) and (not ep.held_under_twin(ident, prop, value, number)):
            return ('12093 KEY-ABSENT', need)
        own = ep.own_values(ident, prop)
        if own and value and (not any((m._near_holds(value, v, m._ignored(prop)) for v in own))) and ep.shelf_says(number, prop, value):
            return ('12096 OWN-VALUE', need)
    gap = ep.near_need(ident, number, True, read, loose)
    return ('12098 near_need', gap[0]) if gap else ('', '')
