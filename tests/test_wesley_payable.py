"""Complete charges are exact objectives; undeclared voucher effects are not."""

from test_wesley_inventory import fresh, record, observe
from strategy_engine import CartLine


def test_complete_charges_quote_supplies_payable_objective_without_final_total():
    state = fresh()
    observe(state, record(price=90))
    lines = [CartLine("a")]
    state.cost_required = True
    assert state.decision_evidence().payable(state, lines) is None
    evidence = state.engine.cost_evidence(lines, mandatory_charges=[15], unit="credits", source_id="quote")
    state.cost_quotes[state.engine._line_scope(lines)] = {"evidence": evidence, "step": 1, "validity": None, "signature": "charges"}
    assert state.decision_evidence().payable(state, lines).amount == 105
    state.engine.note_event(keys=[("a", "")], fields=["@price"])
    assert state.decision_evidence().payable(state, lines) is None


def test_voucher_needs_exact_payable_evidence_instead_of_ignoring_discount():
    state = fresh()
    observe(state, record(price=90))
    lines = [CartLine("a")]
    state.plan["voucher"] = {"kind": "fixed", "discount": 20, "unit": "credits"}
    assert state.decision_evidence().payable(state, lines) is None
    evidence = state.engine.cost_evidence(lines, final_total=70, unit="credits", source_id="quote")
    state.cost_quotes[state.engine._line_scope(lines)] = {"evidence": evidence, "step": 1, "validity": None, "signature": "total"}
    assert state.decision_evidence().payable(state, lines).amount == 70
