"""Scoped inventory, membership and objective proofs from current observations.

These records are not product taxonomies. Every nontrivial relation is read
from an actual supplied contract or shopper confirmation. Missing semantics
remain unresolved; a plan's routing map cannot establish exclusion.
"""
from __future__ import annotations

from copy import deepcopy
from itertools import product as combinations
import re

from profile_support import StoreProfile, _decode, _schema_errors
from strategy_engine import Assessment, CartLine, Criterion, ObjectiveEvidence, Measure, parse_amount, _label, _stable


def evidence_path(value, path):
    if not isinstance(path, list) or any(isinstance(p, bool) or not isinstance(p, (str, int)) for p in path):
        return None
    try:
        for part in path:
            value = value[int(part)] if isinstance(value, list) else value[part]
        return value
    except (ValueError, KeyError, TypeError, IndexError):
        return None


class DecisionEvidence:
    def __init__(self):
        self.intents = {}
        self.memberships = {}
        self.exclusions = {}
        self.discovered = {}
        self.objective = None
        self.opening_claims = {}
        self.question_actions = {}
        self.confirmations = {}

    @staticmethod
    def intent_decision(entry):
        return {"item": str(entry.get("item", "")), "kind": entry.get("kind"), "generic": entry.get("generic") is True, "qualifiers": entry.get("qualifiers", {})}

    def authority(self, state, entry):
        binding = entry.get("authority", {})
        if not isinstance(binding, dict):
            return None
        source = state.sources.get(str(binding.get("source_id")), {})
        if source.get("role") not in {"shopper", "contract", "environment"}:
            return None
        if source.get("role") == "environment":
            supplied = state.tools.get(source.get("tool"), {}).get("function", {}).get("evidence_contract", {})
            allowed = supplied.get("certificate_paths", []) if isinstance(supplied, dict) else []
            if binding.get("path") not in allowed:
                return None
        # A response certificate is authoritative only at a path explicitly
        # designated by its actual tool contract, never arbitrary product JSON.
        value = evidence_path(_decode(source.get("value")), binding.get("path"))
        return value if isinstance(value, dict) else None

    def opening(self, state, policy):
        contract = policy.get("opening_contract")
        if isinstance(contract, dict) and isinstance(contract.get("shopper_path"), list):
            value = evidence_path(policy.get("opening"), contract["shopper_path"])
            if value is not None:
                state.sources["opening_shopper"] = {"role": "shopper", "kind": "opening", "value": value}

    def compile(self, state, patch, step):
        for name in ("item_intents", "membership_evidence", "search_exclusions", "opening_claims", "evidence_questions"):
            if name in patch and (not isinstance(patch[name], list) or any(not isinstance(row, dict) for row in patch[name])):
                raise ValueError(name + ": expected array of objects")
        for entry in patch.get("item_intents", []):
            item, kind = str(entry.get("item", "")), entry.get("kind")
            if item not in state.plan.get("expected_quantities", {}) or not isinstance(kind, str) or not kind.strip() or not state.grounded(entry):
                raise ValueError("item_intents: expected a sourced requested item and kind")
            quote = entry["quote"]
            if not re.search(r"(?<!\w)" + re.escape(kind) + r"(?!\w)", quote, re.I):
                raise ValueError("item_intents.kind: must occur as a phrase in the shopper quote")
            if entry.get("generic") is True and _label(kind) not in {"item", "product"}:
                raise ValueError("item_intents.generic: a named product kind cannot become generic")
            if not isinstance(entry.get("qualifiers", {}), dict):
                raise ValueError("item_intents.qualifiers: expected an object preserving component/use qualifiers")
            prior = self.intents.get(item)
            if prior and self.intent_decision(prior) != self.intent_decision(entry):
                proof = self.authority(state, entry)
                if not proof or self.intent_decision(proof) != self.intent_decision(entry) or proof.get("action") != "replace":
                    raise ValueError("item_intents: changing an established kind needs explicit authority")
                state.engine.note_event(keys=[], requirements_changed=True)
                state.approval_floor = max(state.approval_floor, step)
                state.requirement_floor = max(state.requirement_floor, step)
            self.intents[item] = deepcopy(entry)
        for entry in patch.get("membership_evidence", []):
            key = (str(entry.get("id", "")), str(entry.get("sku", "")), str(entry.get("item", "")))
            if key[0] and key[2] in self.intents:
                self.memberships[key] = deepcopy(entry)
        for entry in patch.get("search_exclusions", []):
            key = (str(entry.get("id", "")), str(entry.get("sku", "")), str(entry.get("item", "")))
            if key[0] and key[2] in self.intents:
                self.exclusions[key] = deepcopy(entry)
        if "objective" in patch:
            entry = patch["objective"]
            if not isinstance(entry, dict) or entry.get("kind") not in {"attributes", "unit_price", "payable_total"} or entry.get("scope") not in {"item", "basket"} or not state.grounded(entry):
                raise ValueError("objective: expected sourced kind and item/basket scope")
            if self.objective and any(entry.get(k) != self.objective.get(k) for k in ("kind", "scope")):
                proof = self.authority(state, entry)
                if not proof or proof.get("action") != "replace" or proof.get("kind") != entry["kind"] or proof.get("scope") != entry["scope"]:
                    raise ValueError("objective: an established objective cannot silently change")
                state.engine.note_event(keys=[], requirements_changed=True)
                state.approval_floor = max(state.approval_floor, step)
                state.requirement_floor = max(state.requirement_floor, step)
            self.objective = deepcopy(entry)
        for entry in patch.get("opening_claims", []):
            identifier = str(entry.get("id", ""))
            if not identifier or str(entry.get("source_id")) != "opening" or not state.grounded(entry, shopper_only=False):
                continue
            previous = self.opening_claims.get(identifier)
            if entry.get("status", "pending") == "pending":
                self.opening_claims.setdefault(identifier, deepcopy(entry))
            elif previous:
                proof = self.authority(state, entry)
                binding = entry.get("authority", {})
                source = state.sources.get(str(binding.get("source_id")), {})
                if source.get("role") == "shopper" and proof and proof.get("claim_id") == identifier and isinstance(proof.get("confirmed"), bool):
                    self.opening_claims.pop(identifier, None)
        for entry in patch.get("evidence_questions", []):
            name, args, path = entry.get("tool_name"), deepcopy(entry.get("args")), entry.get("message_path")
            if name not in state.tools or not isinstance(args, dict) or not isinstance(path, list) or not path or state.catalog.roles.get(name) != "message":
                continue
            kind = entry.get("kind")
            if kind == "membership":
                key, item = (str(entry.get("id", "")), str(entry.get("sku", ""))), str(entry.get("item", ""))
                candidate = state.profile.products.get(key[0])
                if candidate is None or not candidate.opened or item not in self.intents:
                    continue
                snapshot = self.membership_snapshot(state, key, item)
                target_key = (*key, item)
                if self.confirmations.get(target_key, {}).get("snapshot") == snapshot:
                    continue
                facts = state.engine.candidates.get(key)
                if facts is None:
                    continue
                identity = key[0] + (", SKU " + key[1] if key[1] else "")
                text = "For your requested " + self.intents[item]["kind"] + " with qualifiers " + _stable(self.intents[item].get("qualifiers", {})) + ", does the listing " + candidate.title + " (" + identity + ") with observed attributes " + _stable(facts.attributes) + " itself satisfy the requested product kind, including the requested component or bundle? Please answer yes or no."
                binding = {"kind": kind, "key": key, "item": item, "snapshot": snapshot, "step": step}
            elif kind == "opening":
                claim_id = str(entry.get("claim_id", ""))
                claim = self.opening_claims.get(claim_id)
                if claim is None:
                    continue
                text = "Does this opening statement express your own requirement: " + claim["quote"] + "? Please answer yes or no."
                binding = {"kind": kind, "claim_id": claim_id, "quote": claim["quote"], "step": step}
            else:
                continue
            target = args
            try:
                for part in path[:-1]:
                    target = target[int(part)] if isinstance(target, list) else target[part]
                target[int(path[-1]) if isinstance(target, list) else path[-1]] = text
            except (TypeError, ValueError, KeyError, IndexError):
                continue
            if _schema_errors(args, state.tools[name]["function"].get("parameters", {})):
                continue
            signature = _stable((name, args))
            if any(source.get("role") == "shopper" and _stable((source.get("tool"), source.get("args"))) == signature for source in state.sources.values()):
                continue
            self.question_actions[signature] = binding
            state.work.append({"kind": "question", "tool_name": name, "args": args, "required": False, "benefit": 1})

    def membership_snapshot(self, state, key, item):
        candidate = state.profile.products.get(key[0])
        facts = state.engine.candidates.get(key)
        return _stable((self.intent_decision(self.intents.get(item, {})), key, candidate.title, candidate.category, candidate.attributes, facts.attributes, facts.units)) if candidate and facts else ""

    def question_allowed(self, state, full_role, args):
        """An evidence question is one actual action for one current binding."""
        signature = _stable((full_role.get("tool"), args))
        binding = self.question_actions.get(signature)
        if binding is None:
            return True, "not an evidence-confirmation question"
        if any(source.get("role") == "shopper" and _stable((source.get("tool"), source.get("args"))) == signature for source in state.sources.values()):
            return False, "this evidence question already has an actual response"
        if binding.get("kind") == "membership":
            key, item = binding["key"], binding["item"]
            product = state.profile.products.get(key[0])
            if product is None or not product.opened or product.stale or key not in state.engine.candidates or binding.get("snapshot") != self.membership_snapshot(state, key, item):
                return False, "the membership question no longer describes current product and intent evidence"
            return True, "current membership confirmation"
        if binding.get("kind") == "opening":
            claim = self.opening_claims.get(binding.get("claim_id"))
            if claim is None or claim.get("quote") != binding.get("quote") or not state.grounded(claim, shopper_only=False):
                return False, "the opening claim is resolved or its quoted evidence changed"
            return True, "current opening-authority confirmation"
        return False, "unrecognized evidence-question binding"

    def observe(self, state, observation, source_id, kind, args):
        if kind == "message":
            source = state.sources[str(source_id)]
            binding = self.question_actions.get(_stable((source.get("tool"), args)))
            answer = _decode(observation)
            if isinstance(answer, dict) and set(answer) == {"value"}:
                answer = answer["value"]
            answer = True if isinstance(answer, str) and answer.strip().casefold() == "yes" else False if isinstance(answer, str) and answer.strip().casefold() == "no" else answer
            if binding and isinstance(answer, bool) and int(source_id) > binding["step"]:
                if binding["kind"] == "membership" and binding["snapshot"] == self.membership_snapshot(state, binding["key"], binding["item"]):
                    self.confirmations[(*binding["key"], binding["item"])] = {"snapshot": binding["snapshot"], "member": answer, "source_id": str(source_id)}
                elif binding["kind"] == "opening" and binding["claim_id"] in self.opening_claims:
                    self.opening_claims.pop(binding["claim_id"])
                    if answer:
                        state.sources["confirmed_opening:" + binding["claim_id"]] = {"role": "shopper", "kind": "confirmed_opening", "value": {"confirmed_statement": binding["quote"], "response_source_id": str(source_id)}, "tool": source.get("tool"), "args": args}
            return
        if kind not in {"search", "detail", "compare"}:
            return
        view = StoreProfile()
        view.ingest(observation, role=kind, source=source_id, args=args)
        for identifier in view.products:
            self.discovered.setdefault(identifier, set()).add(str(source_id))

    def current_source(self, state, entry, key=None):
        source_id = str(entry.get("source_id", ""))
        source = state.sources.get(source_id, {})
        if not source_id.isdigit() or source.get("role") != "environment" or not state.grounded(entry, shopper_only=False):
            return None
        floor = max(state.requirement_floor, state.event_floor)
        if key:
            floor = max([floor] + [v for (identifier, sku, _), v in state.fact_floors.items() if (identifier, sku) == key])
        return source if int(source_id) >= floor else None

    def member(self, state, key, item):
        item = str(item)
        intent = self.intents.get(item)
        product = state.profile.products.get(key[0])
        if not intent or product is None or not product.opened or product.stale:
            return "unresolved"
        confirmation = self.confirmations.get((*key, item))
        if confirmation and confirmation["snapshot"] == self.membership_snapshot(state, key, item):
            return "member" if confirmation["member"] else "nonmember"
        if intent.get("generic") is True and not intent.get("qualifiers"):
            return "member"
        entry = self.memberships.get((*key, item))
        if not entry or not self.current_source(state, entry, key):
            return "unresolved"
        rule = self.authority(state, entry)
        if not rule or rule.get("kind") != intent["kind"]:
            return "unresolved"
        if intent.get("qualifiers") and rule.get("qualifiers") != intent["qualifiers"]:
            return "unresolved"
        field = rule.get("field")
        actual = product.title if field == "@title" else product.category if field == "@category" else state.engine._field(key, field)[0] if isinstance(field, str) else None
        for status, values_name in (("member", "member_values"), ("nonmember", "nonmember_values")):
            values = rule.get(values_name)
            if isinstance(values, list) and any(state.engine._compare(actual, value, "eq") is True for value in values):
                return status
        return "unresolved"

    def hard_excluded(self, state, key, item):
        if self.member(state, key, item) == "nonmember":
            return True
        entry = self.exclusions.get((*key, str(item)))
        if not entry:
            return False
        source = self.current_source(state, entry, key)
        rule = self.authority(state, entry)
        intent = self.intents.get(str(item), {})
        if not source or not rule or rule.get("kind") != intent.get("kind") or rule.get("authoritative_exclusions") is not True:
            return False
        product = state.profile.products.get(key[0])
        if not key[1] and (product is None or not product.opened) and rule.get("all_variants_excluded") is not True:
            return False
        row = evidence_path(_decode(source.get("value")), entry.get("path"))
        if not isinstance(row, dict) or str(evidence_path(row, entry.get("id_path"))) != key[0] or str(evidence_path(row, entry.get("sku_path")) or "") != key[1]:
            return False
        field = entry.get("field")
        fields = rule.get("fields")
        if not isinstance(field, str) or not isinstance(fields, list) or any(not isinstance(value, str) or not value for value in fields) or field not in fields:
            return False
        actual = evidence_path(row, entry.get("field_path"))
        # Current detail supersedes search-row negatives; an old summary is
        # never a new exclusion certificate for a known offer.
        if max(state.full_steps.get(key[0], -1), state.offer_floors.get((*key, "price"), -1), state.offer_floors.get((*key, "in_stock"), -1)) > int(entry["source_id"]):
            return False
        if field == "@payable_total":
            # A list price is not a payable lower bound. This certificate must
            # include every applicable discount and basket interaction.
            quantity = rule.get("quantity")
            unit = rule.get("unit")
            if rule.get("payable_lower_bounds") is not True or rule.get("discounts_included") is not True or rule.get("basket_coupling_included") is not True or isinstance(quantity, bool) or not isinstance(quantity, int) or quantity != state.plan.get("expected_quantities", {}).get(str(item)) or not isinstance(unit, str):
                return False
            lower = parse_amount(actual, unit)
            budget = parse_amount(state.plan.get("budget"), str(state.plan.get("money_unit", "")))
            return lower is not None and lower.unit == _label(unit) and budget is not None and state.engine._compare(lower, budget, "gt") is True
        units = rule.get("field_units", {})
        actual_unit = units.get(field, "") if isinstance(units, dict) else ""
        if not isinstance(actual_unit, str):
            return False
        for requirement in state.requirements.values():
            if str(requirement.get("item", "1")) != str(item) or requirement.get("hard", True) is not True or requirement.get("field") != field:
                continue
            if hasattr(state, "compare_requirement"):
                result = state.compare_requirement(requirement, actual, actual_unit)
            else:
                result = state.engine._compare(actual, requirement.get("value"), requirement.get("op", "eq"), actual_unit, requirement.get("unit", ""))
                expected = requirement.get("value")
                if isinstance(actual, str) and isinstance(expected, str) and _label(actual) != _label(expected):
                    left, right = set(_label(actual).split()), set(_label(expected).split())
                    if left < right or right < left:
                        result = None
            if result is False:
                return True
        return False

    def price_bound(self, state, identifier, item, line, proof):
        """Use only explicitly guaranteed current unit-price suffix bounds."""
        if not isinstance(proof, dict) or not self.objective or self.objective.get("kind") != "unit_price":
            return False
        criteria = state.plan.get("criteria", [])
        if len(criteria) != 1 or criteria[0].get("field") != "@price" or criteria[0].get("direction", "min") != "min":
            return False
        source = self.current_source(state, proof)
        rule = self.authority(state, proof)
        if not source or not rule or rule.get("authoritative_price_bounds") is not True or rule.get("kind") != self.intents.get(str(item), {}).get("kind"):
            return False
        order = rule.get("order", {})
        expiry = rule.get("valid_through_step")
        if not isinstance(order, dict) or order.get("field") != "@price" or order.get("direction") != "min" or isinstance(order.get("quantity"), bool) or not isinstance(order.get("quantity"), int) or order.get("quantity") != line.quantity or rule.get("all_variants_bound") is not True or isinstance(expiry, bool) or not isinstance(expiry, int) or expiry < state.current_step + 1:
            return False
        rows = evidence_path(source.get("value"), proof.get("rows_path"))
        if not isinstance(rows, list):
            return False
        for row in rows:
            if str(evidence_path(row, proof.get("row_id_path"))) != identifier:
                continue
            sku = str(evidence_path(row, proof.get("row_sku_path")) or "")
            latest = max([state.full_steps.get(identifier, -1), state.event_floor] + [floor for (pid, variant, _), floor in state.offer_floors.items() if pid == identifier and variant == sku])
            if latest > int(proof["source_id"]):
                return False
            value = parse_amount(evidence_path(row, proof.get("row_price_path")), str(order.get("unit", "")))
            selected = state.engine._field(line.key, "@price")[0]
            return value is not None and value.unit == _label(order.get("unit", "")) and isinstance(selected, Measure) and state.engine._compare(value, selected, "ge") is True
        return False

    def pending_ids(self, state, item, *, selected=None, proof=None):
        output = []
        for identifier in set(self.discovered) | set(state.profile.products):
            if selected is not None and self.price_bound(state, identifier, item, selected, proof):
                continue
            keys = [key for key in state.active_keys(str(item)) if key[0] == identifier]
            if not keys:
                key = (identifier, "")
                if not self.hard_excluded(state, key, item):
                    output.append(identifier)
            elif any(self.member(state, key, item) == "unresolved" and state.engine.evaluate(key, item=str(item)).status != "fail" and not self.hard_excluded(state, key, item) for key in keys):
                output.append(identifier)
        return output

    def coverage(self, state, proof, item):
        if not isinstance(proof, dict) or state.plan.get("coverage_complete") is not True:
            return False
        source = self.current_source(state, proof)
        rule = self.authority(state, proof)
        intent = self.intents.get(str(item), {})
        if not source or not rule or rule.get("kind") != intent.get("kind") or rule.get("complete_scope") is not True:
            return False
        if rule.get("tool") != source.get("tool") or _stable(rule.get("args")) != _stable(source.get("args")):
            return False
        total = evidence_path(source.get("value"), proof.get("total_path"))
        more = evidence_path(source.get("value"), proof.get("has_more_path"))
        ids = proof.get("seen_ids")
        if isinstance(total, bool) or not isinstance(total, int) or total < 0 or more is not False or not isinstance(ids, list) or len(set(map(str, ids))) < total:
            return False
        # Coverage ids must be from this exact result, not arbitrary earlier
        # products from another query. Reconcile all earlier pending hits too.
        actual = {identifier for identifier, sources in self.discovered.items() if str(proof.get("source_id")) in sources}
        return set(map(str, ids)) == actual and len(actual) == total

    def payable(self, state, lines):
        evidence = state.current_cost(lines)
        if evidence is not None:
            if not evidence.complete or evidence.requirement_revision != state.engine.requirement_revision or evidence.candidate_revisions != state.engine._cost_revisions(lines) or state.engine._line_scope(evidence.lines) != state.engine._line_scope(lines):
                return None
            if evidence.has_final_total:
                return evidence.final_total if isinstance(evidence.final_total, Measure) else None
        if state.plan.get("voucher") is not None or state.cost_required and evidence is None:
            return None
        unit = str(state.plan.get("money_unit", ""))
        amounts = []
        for line in lines:
            value = state.engine._field(line.key, "@price")[0]
            amount = state.engine._in_unit(value, unit) if isinstance(value, Measure) else None
            if amount is None:
                return None
            amounts.append(amount * line.quantity)
        total = sum(amounts)
        if evidence:
            for charge in evidence.mandatory_charges:
                amount = state.engine._in_unit(charge, unit) if isinstance(charge, Measure) else None
                if amount is None:
                    return None
                total += amount
        return parse_amount(total, unit)

    def optimum(self, state, lines):
        criteria = [Criterion(str(c["field"]), str(c.get("direction", "min")), tuple(c.get("order", []))) for c in state.plan.get("criteria", [])]
        objective = self.objective
        if not criteria and not objective:
            return True, "no optimization objective"
        if not objective:
            return False, "the objective scope and meaning are unresolved"
        if objective["kind"] == "unit_price" and (not criteria or criteria[0].field != "@price"):
            return False, "the declared unit-price objective and criteria disagree"
        if objective["scope"] == "basket":
            return self.basket_optimum(state, lines, objective)
        for line in lines:
            proof = state.plan.get("coverage_evidence")
            if self.pending_ids(state, line.item, selected=line, proof=proof):
                return False, "discovered candidates still have unresolved membership or objectives"
            if not self.coverage(state, state.plan.get("coverage_evidence"), line.item):
                return False, "an optimum needs scoped observed inventory coverage"
            keys = [key for key in state.active_keys(line.item) if self.member(state, key, line.item) != "nonmember"]
            eligibility = state.item_assessments(line.item, line.quantity, context=lines)
            values = None
            if objective["kind"] == "payable_total":
                criteria = [Criterion("@payable_total")]
                values = {key: ObjectiveEvidence((self.payable(state, [CartLine(*key, line.quantity, line.item)]),), line.item, line.quantity) for key in keys}
            ranking = state.engine.rank(keys, criteria, item=line.item, eligibility=eligibility, pareto=state.plan.get("pareto") is True, selected=line.key, quantity=line.quantity, objective_values=values, constraint_assessments=state.constraint_assessments())
            if ranking.unresolved or line.key not in ranking.best:
                return False, "a potentially improving competitor remains or the selection is not optimal"
        return True, "scoped optimality evidence passed"

    def basket_optimum(self, state, lines, objective):
        if objective.get("kind") != "payable_total" or state.plan.get("pareto") is True:
            return False, "this joint objective is unsupported; keep it unresolved"
        quantities = state.plan.get("expected_quantities", {})
        choices = []
        for item, quantity in quantities.items():
            if self.pending_ids(state, item) or not self.coverage(state, state.plan.get("coverage_evidence"), item):
                return False, "joint optimum requires complete scoped inventory"
            keys = [key for key in state.active_keys(item) if self.member(state, key, item) != "nonmember" and not self.hard_excluded(state, key, item)]
            choices.append([CartLine(*key, quantity, item) for key in keys])
        count = 1
        for rows in choices:
            count *= len(rows)
        if not count or count > 4096:
            return False, "joint search exceeds its bounded proof budget"
        selected = self.payable(state, lines)
        if selected is None:
            return False, "the selected payable objective is unresolved"
        for basket in combinations(*choices):
            basket = list(basket)
            assessed = state.engine.preview_cart(basket, budget=state.plan.get("budget"), unit=str(state.plan.get("money_unit", "")), expected_quantities=quantities, same_seller=state.plan.get("same_seller") is True, voucher=state.voucher_rule(), cost_evidence=state.current_cost(basket), constraint_assessments=state.constraint_assessments())
            if assessed.status == "fail":
                continue
            amount = self.payable(state, basket)
            if amount is None:
                return False, "a competitive joint cost is unresolved"
            comparison = state.engine._compare(amount, selected, "lt")
            if comparison is None or comparison is True:
                return False, "a joint alternative could improve the selected basket"
        return True, "bounded joint optimum proved"

    def summary(self):
        return {"item_intents": self.intents, "discovered": {key: sorted(value) for key, value in self.discovered.items()}, "objective": self.objective, "pending_opening_claims": self.opening_claims}
