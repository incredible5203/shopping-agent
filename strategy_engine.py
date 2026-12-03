"""Portable, deterministic shopping invariants for the private ORO variants.

Records, field bindings, units and obligations are supplied by the live-world
adapter. There are deliberately no product-kind, attribute or unit registries.
Winner implementations inspired the interfaces; their source is never imported.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping


CandidateKey = tuple[str, str]
_ABSENT = object()


def _label(value: Any) -> str:
    return " ".join(re.sub(r"([a-z])([A-Z])", r"\1 \2", str(value)).casefold().replace("_", " ").split())


def _decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def _stable(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))


@dataclass(frozen=True)
class Measure:
    amount: Decimal
    unit: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise ValueError("a measure requires a finite Decimal")
        object.__setattr__(self, "unit", _label(self.unit))


def parse_amount(value: Any, unit: str = "", number_format: Mapping[str, Any] | None = None) -> Measure | None:
    """Parse a scalar using literal units and an explicitly supplied number format.

    The adapter must ground a non-default format in the current world. A
    currency prefix is retained as its literal unit, never mapped to a currency
    code. Group separators are accepted only when explicitly supplied.
    """
    if isinstance(value, Measure):
        return value if not unit or _label(unit) == value.unit else None
    if isinstance(value, Mapping):
        # This is our canonical adapter shape, not a guessed raw-world schema.
        if "amount" not in value:
            return None
        return parse_amount(value["amount"], str(value.get("unit", unit)), number_format)
    if isinstance(value, str):
        if number_format is not None and not isinstance(number_format, Mapping):
            return None
        number_format = number_format or {}
        if set(number_format) - {"decimal_separator", "group_separator"}:
            return None
        decimal = number_format.get("decimal_separator", ".")
        group = number_format.get("group_separator")
        if not isinstance(decimal, str) or len(decimal) != 1 or decimal.isalnum() or decimal.isspace() or decimal in "+-":
            return None
        if group is not None and (not isinstance(group, str) or len(group) != 1 or group.isalnum() or group in "+-" or group == decimal):
            return None
        integer = r"\d+"
        if group is not None:
            integer = rf"(?:\d+|\d{{1,3}}(?:{re.escape(group)}\d{{3}})+)"
        numeric = rf"[+-]?(?:{integer}(?:{re.escape(decimal)}\d*)?|{re.escape(decimal)}\d+)"
        suffix = re.fullmatch(rf"\s*({numeric})\s*([^\d]*)\s*", value)
        prefix = re.fullmatch(rf"\s*([^\d]*?)\s*({numeric})\s*", value) if suffix is None else None
        if suffix:
            scalar, observed = suffix.group(1), suffix.group(2)
        elif prefix:
            observed, scalar = prefix.group(1), prefix.group(2)
        else:
            return None
        if group is not None:
            scalar = scalar.replace(group, "")
        number = _decimal(scalar.replace(decimal, "."))
        observed_unit = _label(observed)
        if unit and observed_unit and observed_unit != _label(unit):
            return None
        return Measure(number, observed_unit or _label(unit)) if number is not None else None
    number = _decimal(value)
    return Measure(number, _label(unit)) if number is not None else None


def measure(value: Any, unit: str = "") -> Measure | None:
    """Parse one scalar without unit aliases or an assumed grouping format."""
    return parse_amount(value, unit)


@dataclass(frozen=True)
class Constraint:
    field: str
    value: Any = None
    op: str = "eq"
    item: str = "1"
    unit: str = ""
    reference: CandidateKey | None = None
    reference_field: str = ""
    hard: bool = True

    def __post_init__(self) -> None:
        if self.op not in {"eq", "ne", "lt", "le", "gt", "ge", "one_of"}:
            raise ValueError("unsupported constraint operator")
        if not isinstance(self.field, str) or not self.field.strip() or not isinstance(self.item, (str, int)) or isinstance(self.item, bool) or not str(self.item):
            raise ValueError("a constraint requires an observed field binding and item scope")
        object.__setattr__(self, "item", str(self.item))
        if self.op == "one_of" and not isinstance(self.value, (tuple, list, set, frozenset)):
            raise ValueError("one_of requires explicit alternatives")


@dataclass(frozen=True)
class Criterion:
    field: str
    direction: str = "min"
    order: tuple[Any, ...] = ()

    def __post_init__(self) -> None:
        if self.direction not in {"min", "max"}:
            raise ValueError("ranking direction must be min or max")


@dataclass
class CandidateState:
    key: CandidateKey
    attributes: dict[str, Any] = field(default_factory=dict)
    units: dict[str, str] = field(default_factory=dict)
    price: Measure | None = None
    in_stock: bool | None = None
    seller: str = ""
    revision: int = 0
    stale: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class Assessment:
    status: str
    failures: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    satisfied: tuple[str, ...] = ()

    @property
    def passed(self) -> bool:
        return self.status == "pass"


@dataclass(frozen=True)
class Ranking:
    ranked: tuple[CandidateKey, ...]
    rejected: tuple[CandidateKey, ...]
    unresolved: tuple[CandidateKey, ...]
    globally_proven: bool = False
    best: tuple[CandidateKey, ...] = ()
    pruned: tuple[CandidateKey, ...] = ()


@dataclass(frozen=True)
class ObjectiveEvidence:
    """Adapter-certified objective values for one exact item/quantity scope.

    Numeric axes require a Measure or explicit amount/unit record. ``exact``
    false means optimistic bounds in each criterion's direction, never actual
    values with which a candidate can win. The adapter verifies source,
    freshness, SKU, discounts and any basket coupling before constructing it.
    """

    values: tuple[Any, ...]
    item: str = "1"
    quantity: int = 1
    exact: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.values, tuple):
            raise ValueError("objective values require an explicit tuple")
        if not isinstance(self.item, (str, int)) or isinstance(self.item, bool) or not str(self.item):
            raise ValueError("objective evidence requires an item scope")
        if isinstance(self.quantity, bool) or not isinstance(self.quantity, int) or self.quantity < 1:
            raise ValueError("objective evidence requires a positive quantity")
        if not isinstance(self.exact, bool):
            raise ValueError("objective evidence exact flag must be boolean")
        object.__setattr__(self, "item", str(self.item))


@dataclass(frozen=True)
class CartLine:
    identifier: str
    sku: str = ""
    quantity: int = 1
    item: str = "1"

    def __post_init__(self) -> None:
        if not isinstance(self.identifier, (str, int)) or isinstance(self.identifier, bool) or not str(self.identifier):
            raise ValueError("cart line requires a candidate identifier")
        if not isinstance(self.item, (str, int)) or isinstance(self.item, bool) or not str(self.item):
            raise ValueError("cart line requires an item scope")
        object.__setattr__(self, "identifier", str(self.identifier))
        object.__setattr__(self, "sku", str(self.sku))
        object.__setattr__(self, "item", str(self.item))

    @property
    def key(self) -> CandidateKey:
        return (self.identifier, self.sku)


@dataclass(frozen=True)
class CostEvidence:
    """Observed costs for one exact request and evidence revision snapshot.

    Source freshness is checked by the live adapter before this is created.
    A final total can raise the current computed cost, never silently supply
    an unexplained discount. Explicit verified discounts use VoucherRule.
    """

    lines: tuple[CartLine, ...]
    candidate_revisions: tuple[tuple[CandidateKey, int], ...]
    requirement_revision: int
    unit: str
    mandatory_charges: tuple[Measure | None, ...] = ()
    final_total: Measure | None = None
    has_final_total: bool = False
    complete: bool = True
    source_id: str = ""


@dataclass(frozen=True)
class CatalogVisibility:
    """A scoped, recomputed view, never a permanent product blacklist."""

    eligible: tuple[CandidateKey, ...]
    excluded: tuple[CandidateKey, ...]
    pending: tuple[CandidateKey, ...]
    assessments: Mapping[CandidateKey, Assessment]
    item: str
    quantity: int
    unit: str
    requirement_revision: int


@dataclass(frozen=True)
class VoucherRule:
    """All values and eligibility rules must come from the actual task."""

    kind: str
    discount: Any
    threshold: Any = 0
    cap: Any = None
    unit: str = ""
    same_seller: bool = False
    eligible_keys: frozenset[CandidateKey] | None = None
    must_apply: bool = False
    strict_threshold: bool = False

    def __post_init__(self) -> None:
        rate = _decimal(self.discount)
        if self.kind not in {"fixed", "percent"} or rate is None or rate < 0:
            raise ValueError("invalid task-supplied voucher")
        if self.kind == "percent" and rate > 100:
            raise ValueError("percent is expressed on the explicit 0–100 scale")
        if _decimal(self.threshold) is None or _decimal(self.threshold) < 0:
            raise ValueError("invalid voucher threshold")
        if self.cap is not None and (_decimal(self.cap) is None or _decimal(self.cap) < 0):
            raise ValueError("invalid voucher cap")


@dataclass(frozen=True)
class Procedure:
    identifier: str
    depends_on: tuple[str, ...] = ()
    steps: int = 1
    questions: int = 0
    required: bool = True
    terminal: bool = False
    repeat_on_change: bool = False
    applies_to: str = "both"

    def __post_init__(self) -> None:
        if not self.identifier or isinstance(self.steps, bool) or not isinstance(self.steps, int) or self.steps < 1:
            raise ValueError("procedure needs an identifier and positive integer step cost")
        if isinstance(self.questions, bool) or not isinstance(self.questions, int) or self.questions < 0:
            raise ValueError("invalid question cost")
        if not isinstance(self.applies_to, str) or self.applies_to not in {"buy", "decline", "both"}:
            raise ValueError("procedure applicability must be buy, decline or both")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    reserved_steps: int = 0


@dataclass(frozen=True)
class PolicyConfig:
    name: str
    work_order: tuple[str, ...]


POLICIES = {
    "single_precision": PolicyConfig("single_precision", ("verify", "retrieve", "question", "compare", "refresh")),
    "multi_optimizer": PolicyConfig("multi_optimizer", ("compare", "retrieve", "verify", "question", "refresh")),
    "mixed_adaptive": PolicyConfig("mixed_adaptive", ("refresh", "question", "verify", "compare", "retrieve")),
}


class StrategyEngine:
    """Namespaced state; it never shares a winner engine's ``__dict__``."""

    def __init__(self, config: PolicyConfig | str = "mixed_adaptive", *, unit_scales: Mapping[str, tuple[str, Any]] | None = None) -> None:
        self.config = POLICIES[config] if isinstance(config, str) else config
        self.unit_scales: dict[str, tuple[str, Decimal]] = {}
        for unit, (dimension, factor) in (unit_scales or {}).items():
            number = _decimal(factor)
            if not dimension or number is None or number <= 0:
                raise ValueError("runtime unit scale must have a dimension and positive finite factor")
            self.unit_scales[_label(unit)] = (dimension, number)
        self.candidates: dict[CandidateKey, CandidateState] = {}
        self.requirements: tuple[Constraint, ...] = ()
        self.requirements_known = False
        self.requirement_revision = 0
        self.procedure_revision = 0
        self.procedures: dict[str, Procedure] = {}
        self.completed: dict[str, str] = {}
        self._reviews: dict[str, bool] = {}
        self._cart_signature = ""
        self._cart_keys: set[CandidateKey] = set()

    def _aligned(self, left: Measure, right: Measure) -> tuple[Decimal, Decimal] | None:
        if left.unit == right.unit:
            return left.amount, right.amount
        first, second = self.unit_scales.get(left.unit), self.unit_scales.get(right.unit)
        if first and second and first[0] == second[0]:
            return left.amount * first[1], right.amount * second[1]
        return None

    def set_requirements(self, requirements: Iterable[Constraint], *, complete: bool = True) -> None:
        newer = tuple(requirements)
        if newer != self.requirements or complete != self.requirements_known:
            self.requirements = newer
            self.requirements_known = complete
            self.requirement_revision += 1
            self._invalidate_procedures()
            self._reviews.clear()

    def upsert_candidate(self, identifier: str, attributes: Mapping[str, Any], *, sku: str = "", units: Mapping[str, str] | None = None, price: Any = _ABSENT, price_unit: str = "", in_stock: Any = _ABSENT, seller: Any = _ABSENT, replace: bool = True) -> CandidateState:
        key = (str(identifier), str(sku))
        if not key[0]:
            raise ValueError("candidate identity is required")
        state = self.candidates.setdefault(key, CandidateState(key))
        before = _stable((state.attributes, state.units, state.price, state.in_stock, state.seller, sorted(state.stale)))
        previous_fields = {_label(name) for name in state.attributes}
        if replace:
            state.attributes = dict(attributes)
            state.units = dict(units or {})
            state.stale.difference_update(previous_fields)
        else:
            state.attributes.update(attributes)
            state.units.update(units or {})
        state.stale.difference_update(_label(name) for name in attributes)
        if price is not _ABSENT:
            state.price = measure(price, price_unit)
            state.stale.discard("@price")
        if in_stock is not _ABSENT:
            state.in_stock = in_stock if isinstance(in_stock, bool) else None
            state.stale.discard("@stock")
        if seller is not _ABSENT:
            state.seller = str(seller) if seller is not None else ""
            state.stale.discard("@seller")
        after = _stable((state.attributes, state.units, state.price, state.in_stock, state.seller, sorted(state.stale)))
        if before != after:
            state.revision += 1
            self._reviews.clear()
            if key in self._cart_keys or any(constraint.reference == key for constraint in self.requirements):
                self._invalidate_procedures()
        return state

    def note_event(self, keys: Iterable[CandidateKey] | None = None, *, fields: Iterable[str] = (), requirements_changed: bool = False) -> None:
        fields = tuple(fields)
        changed_keys = list(keys) if keys is not None else list(self.candidates)
        for key in changed_keys:
            state = self.candidates.get(key)
            if state:
                state.stale.update(_label(name) for name in fields) if fields else state.stale.update({_label(name) for name in state.attributes} | {"@price", "@stock", "@seller"})
                state.revision += 1
        if requirements_changed:
            self.requirement_revision += 1
        self._reviews.clear()
        if keys is None or requirements_changed or any(key in self._cart_keys or any(constraint.reference == key for constraint in self.requirements) for key in changed_keys):
            self._invalidate_procedures()

    def _field(self, key: CandidateKey, name: str) -> tuple[Any, str]:
        state = self.candidates.get(key)
        if state is None or _label(name) in state.stale:
            return _ABSENT, ""
        if name == "@price":
            return (state.price, "") if state.price is not None else (_ABSENT, "")
        if name == "@stock":
            return (state.in_stock, "") if state.in_stock is not None else (_ABSENT, "")
        if name == "@seller":
            return (state.seller, "") if state.seller else (_ABSENT, "")
        names = [observed for observed in state.attributes if _label(observed) == _label(name)]
        if not names or len({_stable(state.attributes[observed]) for observed in names}) != 1:
            return _ABSENT, ""
        return state.attributes[names[0]], state.units.get(names[0], "")

    def _compare(self, actual: Any, expected: Any, op: str, actual_unit: str = "", expected_unit: str = "") -> bool | None:
        if actual is _ABSENT or actual is None or expected is None or isinstance(actual, (dict, list, tuple, set, frozenset)):
            return None
        if op == "one_of":
            results = [self._compare(actual, value, "eq", actual_unit, expected_unit) for value in expected]
            return True if True in results else None if None in results else False
        first, second = measure(actual, actual_unit), measure(expected, expected_unit)
        if first is not None and second is not None:
            aligned = self._aligned(first, second)
            if aligned is None:
                return None
            left, right = aligned
        elif op in {"lt", "le", "gt", "ge"}:
            return None
        elif isinstance(actual, bool) or isinstance(expected, bool):
            if not isinstance(actual, bool) or not isinstance(expected, bool):
                return False
            left, right = actual, expected
        else:
            left, right = _label(actual), _label(expected)
        if op == "eq":
            return left == right
        if op == "ne":
            return left != right
        if op == "lt":
            return left < right
        if op == "le":
            return left <= right
        if op == "gt":
            return left > right
        return left >= right

    def evaluate(self, identifier: str | CandidateKey, *, sku: str = "", item: str = "1") -> Assessment:
        key = identifier if isinstance(identifier, tuple) else (identifier, sku)
        failed, unknown, satisfied = [], [], []
        if key not in self.candidates:
            return Assessment("unknown", unknown=("candidate has not been observed",))
        if not self.requirements_known:
            return Assessment("unknown", unknown=("requirement plan is unresolved",))
        for constraint in self.requirements:
            if constraint.item != item or not constraint.hard:
                continue
            value, actual_unit = self._field(key, constraint.field)
            expected, expected_unit = constraint.value, constraint.unit
            if constraint.reference:
                expected, expected_unit = self._field(constraint.reference, constraint.reference_field or constraint.field)
                if expected is _ABSENT:
                    unknown.append(constraint.field + ": reference is unresolved")
                    continue
            result = self._compare(value, expected, constraint.op, actual_unit, expected_unit)
            (satisfied if result is True else failed if result is False else unknown).append(constraint.field)
        return Assessment("fail" if failed else "unknown" if unknown else "pass", tuple(failed), tuple(unknown), tuple(satisfied))

    def _constraint_assessment(self, key: CandidateKey, item: str, constraint_assessments) -> Assessment:
        """Use adapter-verified semantics only for this candidate/item pair."""
        raw = self.evaluate(key, item=item)
        scoped = (key, str(item))
        if key not in self.candidates or not self.requirements_known or constraint_assessments is None or scoped not in constraint_assessments:
            return raw
        supplied = constraint_assessments[scoped]
        if not isinstance(supplied, Assessment) or not isinstance(supplied.status, str) or supplied.status not in {"pass", "fail", "unknown"}:
            return Assessment("unknown", unknown=("scoped constraint evidence is invalid",))
        return supplied

    def _objective_axes(self, key: CandidateKey, criteria: tuple[Criterion, ...], *, item: str = "1", quantity: int = 1, objective_values: Mapping[CandidateKey, ObjectiveEvidence] | None = None):
        evidence = objective_values.get(key) if objective_values is not None else None
        if objective_values is not None and (not isinstance(evidence, ObjectiveEvidence) or evidence.item != item or evidence.quantity != quantity or len(evidence.values) != len(criteria)):
            return tuple((None, None) for _ in criteria), False
        output = []
        for index, criterion in enumerate(criteria):
            value, unit = (evidence.values[index], "") if evidence is not None else self._field(key, criterion.field)
            if criterion.order:
                matches = [index for index, option in enumerate(criterion.order) if self._compare(value, option, "eq", unit) is True]
                if not matches:
                    output.append((None, None))
                    continue
                number = Decimal(matches[0])
                dimension = ("ordinal",)
            else:
                if evidence is not None and not isinstance(value, Measure) and not (isinstance(value, Mapping) and "amount" in value and isinstance(value.get("unit"), str)):
                    output.append((None, None))
                    continue
                numeric = measure(value, unit)
                if numeric is None:
                    output.append((None, None))
                    continue
                scale = self.unit_scales.get(numeric.unit)
                number = numeric.amount * scale[1] if scale else numeric.amount
                dimension = ("supplied", scale[0]) if scale else ("literal", numeric.unit)
            output.append((number if criterion.direction == "min" else -number, dimension))
        return tuple(output), evidence.exact if evidence is not None else True

    def _rank_values(self, key: CandidateKey, criteria: tuple[Criterion, ...]) -> tuple[Decimal, ...] | None:
        axes, _ = self._objective_axes(key, criteria)
        return tuple(number for number, _ in axes) if all(number is not None for number, _ in axes) else None

    @staticmethod
    def _cannot_improve(axes, selected_axes, *, pareto: bool) -> bool:
        """Use only comparable known axes, never infer an unknown value."""
        comparisons = []
        for (number, dimension), (selected, selected_dimension) in zip(axes, selected_axes):
            comparable = number is not None and dimension == selected_dimension
            comparison = (number > selected) - (number < selected) if comparable else None
            if pareto:
                if comparison == 1:
                    return True  # A worse axis rules out domination.
                comparisons.append(comparison)
            else:
                if comparison is None:
                    return False
                if comparison:
                    return comparison == 1  # Earlier axes already tied.
        return all(comparison == 0 for comparison in comparisons) if pareto else True

    def rank(self, keys: Iterable[CandidateKey], criteria: Iterable[Criterion] = (), *, item: str = "1", quantity: int = 1, pareto: bool = False, coverage_complete: bool = False, eligibility: Mapping[CandidateKey, Assessment] | None = None, selected: CandidateKey | None = None, objective_values: Mapping[CandidateKey, ObjectiveEvidence] | None = None, constraint_assessments: Mapping[tuple[CandidateKey, str], Assessment] | None = None) -> Ranking:
        """Rank hard-feasible offers, optionally intersecting purchase evidence.

        The live adapter supplies stock/cost/quantity assessments for the same
        item and SKU scope. An absent assessment is unknown, never permission
        to omit a potentially better offer. This cannot override constraints.
        ``best`` retains objective ties; identifiers only stabilize display.
        With a fully verified selected candidate, unresolved alternatives may
        be pruned only if their objective evidence proves they cannot improve
        it. Pruning never changes their purchase assessment. Coverage remains
        an independent adapter proof. Overrides never fall back to unit price.
        Pareto pruning proves the selected member only, so it cannot certify
        the entire returned verified frontier as globally complete.
        """
        criteria = tuple(criteria)
        keys = tuple(dict.fromkeys(keys))
        item = str(item)
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            return Ranking((), (), keys)
        rejected, unresolved, feasible, pruned = [], [], [], []
        records = {}
        for key in keys:
            assessment = self._constraint_assessment(key, item, constraint_assessments)
            purchase = eligibility.get(key) if eligibility is not None else assessment
            axes, exact = self._objective_axes(key, criteria, item=item, quantity=quantity, objective_values=objective_values)
            records[key] = (assessment, purchase, axes, exact)
        selected_record = records.get(selected)
        selected_axes = None
        if selected_record is not None:
            assessment, purchase, axes, exact = selected_record
            if assessment.passed and isinstance(purchase, Assessment) and purchase.passed and exact and all(number is not None for number, _ in axes):
                selected_axes = axes
        units_seen = [dimension for _, dimension in selected_axes] if selected_axes is not None else None
        incompatible_units = False
        for key in keys:
            assessment, purchase, axes, exact = records[key]
            if assessment.status == "fail" or isinstance(purchase, Assessment) and purchase.status == "fail":
                rejected.append(key)
                continue
            complete = exact and all(number is not None for number, _ in axes)
            incompatible = complete and units_seen is not None and any(dimension != previous for (_, dimension), previous in zip(axes, units_seen))
            if not assessment.passed or not isinstance(purchase, Assessment) or not purchase.passed or not complete or incompatible:
                if selected_axes is not None and key != selected and self._cannot_improve(axes, selected_axes, pareto=pareto):
                    pruned.append(key)
                else:
                    unresolved.append(key)
                    incompatible_units |= incompatible and selected_axes is None
                continue
            if units_seen is None:
                units_seen = [dimension for _, dimension in axes]
            feasible.append((tuple(number for number, _ in axes), key))
        if incompatible_units:
            unresolved.extend(key for _, key in feasible)
            feasible = []
        if pareto:
            feasible = [(values, key) for values, key in feasible if not any(all(a <= b for a, b in zip(other, values)) and any(a < b for a, b in zip(other, values)) for other, other_key in feasible if other_key != key)]
        feasible.sort(key=lambda pair: (pair[0], pair[1]))
        best = tuple(key for values, key in feasible if pareto or values == feasible[0][0])
        return Ranking(tuple(key for _, key in feasible), tuple(rejected), tuple(unresolved), bool(coverage_complete and not unresolved and not (pareto and pruned)), best, tuple(pruned))

    def cost_evidence(self, lines: Iterable[CartLine], *, mandatory_charges: Iterable[Any] = (), final_total: Any = _ABSENT, unit: str = "", complete: bool = True, source_id: str = "") -> CostEvidence:
        """Bind tool-derived charges/quote to current exact lines and revisions.

        ``complete=False`` means that a live request/tool declared an unresolved
        charge or final quote. Absence of such a declaration preserves the
        existing price-only contract; no fee or unit schedule is invented.
        """
        lines = tuple(lines)
        if not isinstance(complete, bool) or any(not isinstance(line, CartLine) for line in lines):
            raise ValueError("cost evidence requires typed lines and completeness")
        return CostEvidence(lines, self._cost_revisions(lines), self.requirement_revision, _label(unit), tuple(measure(charge, unit) for charge in mandatory_charges), measure(final_total, unit) if final_total is not _ABSENT else None, final_total is not _ABSENT, complete, str(source_id))

    def _cost_revisions(self, lines: Iterable[CartLine]) -> tuple[tuple[CandidateKey, int], ...]:
        return tuple(sorted((key, self.candidates[key].revision if key in self.candidates else -1) for key in {line.key for line in lines}))

    @staticmethod
    def _line_scope(lines: Iterable[CartLine]) -> str:
        return _stable(sorted(((line.item, line.identifier, line.sku, line.quantity) for line in lines), key=_stable))

    def candidate_visibility(self, keys: Iterable[CandidateKey], *, item: str = "1", quantity: int = 1, budget: Any = None, unit: str = "", voucher: VoucherRule | None = None, same_seller: bool = False, cost_by_key: Mapping[CandidateKey, CostEvidence] | None = None, constraint_assessments: Mapping[tuple[CandidateKey, str], Assessment] | None = None) -> CatalogVisibility:
        """Preview exact item/SKU/quantity alternatives without observing a cart.

        Other requested item scopes are not treated as missing from this local
        view. A whole basket still requires preview_cart/assess_cart. Unknown
        cost or stock remains pending; every call reads current engine facts.
        """
        item = str(item)
        eligible, excluded, pending, assessments = [], [], [], {}
        for key in dict.fromkeys(keys):
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
                result = Assessment("unknown", unknown=("requested quantity is unresolved",))
            else:
                result = self._assess_cart((CartLine(key[0], key[1], quantity, item),), budget=budget, unit=unit, expected_quantities={item: quantity}, same_seller=same_seller, voucher=voucher, cost_evidence=(cost_by_key or {}).get(key), require_money=True, required_items={item}, constraint_assessments=constraint_assessments)
            assessments[key] = result
            (eligible if result.passed else excluded if result.status == "fail" else pending).append(key)
        return CatalogVisibility(tuple(eligible), tuple(excluded), tuple(pending), assessments, item, quantity, _label(unit), self.requirement_revision)

    def assess_cart(self, lines: Iterable[CartLine], *, budget: Any = None, unit: str = "", expected_quantities: Mapping[str, int] | None = None, same_seller: bool = False, voucher: VoucherRule | None = None, require_stock: bool = True, cost_evidence: CostEvidence | None = None, constraint_assessments: Mapping[tuple[CandidateKey, str], Assessment] | None = None) -> Assessment:
        lines = tuple(lines)
        self.observe_cart(lines)
        return self.preview_cart(lines, budget=budget, unit=unit, expected_quantities=expected_quantities, same_seller=same_seller, voucher=voucher, require_stock=require_stock, cost_evidence=cost_evidence, constraint_assessments=constraint_assessments)

    def preview_cart(self, lines: Iterable[CartLine], *, budget: Any = None, unit: str = "", expected_quantities: Mapping[str, int] | None = None, same_seller: bool = False, voucher: VoucherRule | None = None, require_stock: bool = True, cost_evidence: CostEvidence | None = None, constraint_assessments: Mapping[tuple[CandidateKey, str], Assessment] | None = None) -> Assessment:
        """Assess final invariants without changing approvals, cart or reviews."""
        return self._assess_cart(tuple(lines), budget=budget, unit=unit, expected_quantities=expected_quantities, same_seller=same_seller, voucher=voucher, require_stock=require_stock, cost_evidence=cost_evidence, constraint_assessments=constraint_assessments)

    def _assess_cart(self, lines: tuple[CartLine, ...], *, budget: Any = None, unit: str = "", expected_quantities: Mapping[str, int] | None = None, same_seller: bool = False, voucher: VoucherRule | None = None, require_stock: bool = True, cost_evidence: CostEvidence | None = None, require_money: bool = False, required_items: set[str] | None = None, constraint_assessments: Mapping[tuple[CandidateKey, str], Assessment] | None = None) -> Assessment:
        failed, unknown, satisfied = [], [], []
        if not lines:
            return Assessment("unknown", unknown=("cart is empty",))
        quantities: dict[str, int] = {}
        amounts: dict[CandidateKey, Decimal] = {}
        sellers: set[str] = set()
        seller_by_key: dict[CandidateKey, str] = {}
        need_money = require_money or budget is not None or voucher is not None or cost_evidence is not None
        target_unit = unit or (voucher.unit if voucher else "") or (cost_evidence.unit if isinstance(cost_evidence, CostEvidence) else "")
        valid_cost = isinstance(cost_evidence, CostEvidence) and cost_evidence.requirement_revision == self.requirement_revision and cost_evidence.candidate_revisions == self._cost_revisions(lines) and self._line_scope(cost_evidence.lines) == self._line_scope(lines)
        if cost_evidence is not None and not valid_cost:
            unknown.append("cost evidence is stale or scoped to another request")
        if valid_cost and cost_evidence.complete is not True:
            unknown.append("mandatory charges/final quote are unresolved")
        for line in lines:
            if isinstance(line.quantity, bool) or not isinstance(line.quantity, int) or line.quantity < 1:
                failed.append("quantity must be a positive integer")
                continue
            quantities[line.item] = quantities.get(line.item, 0) + line.quantity
            result = self._constraint_assessment(line.key, line.item, constraint_assessments)
            failed.extend(result.failures)
            unknown.extend(result.unknown)
            stock, _ = self._field(line.key, "@stock")
            if require_stock and stock is not True:
                (failed if stock is False else unknown).append("current stock: " + line.identifier)
            seller, _ = self._field(line.key, "@seller")
            if seller is not _ABSENT:
                sellers.add(seller)
                seller_by_key[line.key] = seller
            elif same_seller or (voucher and voucher.same_seller and (voucher.eligible_keys is None or line.key in voucher.eligible_keys)):
                unknown.append("seller: " + line.identifier)
            if need_money:
                price, _ = self._field(line.key, "@price")
                amount = self._in_unit(price, target_unit) if isinstance(price, Measure) else None
                if amount is None or amount < 0:
                    unknown.append("price/unit: " + line.identifier)
                else:
                    amounts[line.key] = amounts.get(line.key, Decimal(0)) + amount * line.quantity
        for item, quantity in (expected_quantities or {}).items():
            if quantities.get(item, 0) != quantity:
                failed.append("required quantity: " + item)
        if expected_quantities is not None:
            failed.extend("unexpected item: " + item for item in quantities if item not in expected_quantities)
        for item in {constraint.item for constraint in self.requirements if constraint.hard and (required_items is None or constraint.item in required_items)}:
            if not quantities.get(item):
                failed.append("missing required item: " + item)
        if same_seller and len(sellers) > 1:
            failed.append("cart requires one seller")
        if need_money and len(amounts) == len({line.key for line in lines}):
            total = sum(amounts.values(), Decimal(0))
            if voucher:
                eligible = sum((amount for key, amount in amounts.items() if voucher.eligible_keys is None or key in voucher.eligible_keys), Decimal(0))
                threshold = self._in_unit(measure(voucher.threshold, voucher.unit), target_unit)
                fixed = self._in_unit(measure(voucher.discount, voucher.unit), target_unit) if voucher.kind == "fixed" else _decimal(voucher.discount)
                discount_cap = self._in_unit(measure(voucher.cap, voucher.unit), target_unit) if voucher.cap is not None else None
                if threshold is None or fixed is None or (voucher.cap is not None and discount_cap is None):
                    return Assessment("fail" if failed else "unknown", tuple(failed), tuple(unknown + ["voucher units are unresolved"]))
                threshold_met = eligible > threshold if voucher.strict_threshold else eligible >= threshold
                eligible_keys = [key for key in amounts if voucher.eligible_keys is None or key in voucher.eligible_keys]
                voucher_sellers = {seller_by_key[key] for key in eligible_keys if key in seller_by_key}
                seller_unknown = any(key not in seller_by_key for key in eligible_keys)
                triggered = threshold_met and bool(eligible_keys) and (not voucher.same_seller or (len(voucher_sellers) == 1 and not seller_unknown))
                if voucher.must_apply and not triggered and (not threshold_met or not (voucher.same_seller and seller_unknown)):
                    failed.append("voucher applicability not established")
                discount = Decimal(0)
                if triggered:
                    discount = fixed if voucher.kind == "fixed" else eligible * fixed / Decimal(100)
                    if voucher.cap is not None:
                        discount = min(discount, discount_cap)
                    discount = min(eligible, discount)
                total -= discount
            if valid_cost:
                for charge in cost_evidence.mandatory_charges:
                    amount = self._in_unit(charge, target_unit) if isinstance(charge, Measure) else None
                    if amount is None or amount < 0:
                        unknown.append("mandatory charge/unit is unresolved")
                    else:
                        total += amount
                if cost_evidence.has_final_total:
                    observed = self._in_unit(cost_evidence.final_total, target_unit) if isinstance(cost_evidence.final_total, Measure) else None
                    if observed is None or observed < 0:
                        unknown.append("final total/unit is unresolved")
                    else:
                        total = max(total, observed)
            if budget is not None:
                cap = _decimal(budget)
                if cap is None or cap < 0:
                    unknown.append("budget is not a finite nonnegative amount")
                elif total > cap:
                    failed.append("basket exceeds budget")
                else:
                    satisfied.append("basket within budget")
        return Assessment("fail" if failed else "unknown" if unknown else "pass", tuple(failed), tuple(unknown), tuple(satisfied))

    def _in_unit(self, value: Measure, target: str) -> Decimal | None:
        target = _label(target)
        if value.unit == target:
            return value.amount
        first, second = self.unit_scales.get(value.unit), self.unit_scales.get(target)
        return value.amount * first[1] / second[1] if first and second and first[0] == second[0] else None

    def observe_cart(self, lines: Iterable[CartLine]) -> None:
        """Quantity-only changes invalidate approval just like a product change."""
        lines = tuple(lines)
        signature = _stable(sorted((line.item, line.identifier, line.sku, line.quantity) for line in lines))
        if signature != self._cart_signature:
            self._cart_signature = signature
            self._cart_keys = {line.key for line in lines}
            self._reviews.clear()
            self._invalidate_procedures()

    def set_procedures(self, procedures: Iterable[Procedure]) -> None:
        values = tuple(procedures)
        table = {procedure.identifier: procedure for procedure in values}
        if len(table) != len(values):
            raise ValueError("duplicate procedure identifiers")
        visiting, visited = set(), set()

        def visit(identifier: str) -> None:
            if identifier not in table or identifier in visiting:
                raise ValueError("unknown or cyclic procedure dependency")
            if identifier in visited:
                return
            visiting.add(identifier)
            for dependency in table[identifier].depends_on:
                visit(dependency)
                outcomes = {"buy", "decline"} if table[identifier].applies_to == "both" else {table[identifier].applies_to}
                dependency_outcomes = {"buy", "decline"} if table[dependency].applies_to == "both" else {table[dependency].applies_to}
                if not outcomes <= dependency_outcomes:
                    raise ValueError("procedure dependency is unavailable for an applicable outcome")
            visiting.remove(identifier)
            visited.add(identifier)

        for identifier in table:
            visit(identifier)
        if table != self.procedures:
            self.procedures, self.completed = table, {}
            self.procedure_revision += 1
            self._reviews.clear()

    def complete_procedure(self, identifier: str, *, success: Any, evidence: str = "") -> bool:
        procedure = self.procedures[identifier]
        if success is not True or not evidence or any(dependency not in self.completed for dependency in procedure.depends_on):
            return False
        self.completed[identifier] = evidence
        self.procedure_revision += 1
        self._reviews.clear()
        return True

    def _invalidate_procedures(self) -> None:
        invalid = {identifier for identifier in self.completed if self.procedures[identifier].repeat_on_change}
        while True:
            more = {identifier for identifier in self.completed if any(dependency in invalid for dependency in self.procedures[identifier].depends_on)}
            if more <= invalid:
                break
            invalid.update(more)
        for identifier in invalid:
            self.completed.pop(identifier, None)
        if invalid:
            self.procedure_revision += 1

    def schedule(self, action: str | Procedure, *, steps_left: int, questions_left: int | None = None, finish_reserve: int = 1, outcome: str | None = None) -> Decision:
        procedure = self.procedures[action] if isinstance(action, str) else action
        if outcome is not None and (not isinstance(outcome, str) or outcome not in {"buy", "decline"}):
            return Decision(False, "procedure outcome is invalid")
        if outcome is not None and procedure.applies_to not in {"both", outcome}:
            return Decision(False, "procedure does not apply to this outcome")
        if isinstance(steps_left, bool) or not isinstance(steps_left, int) or steps_left < 0 or (questions_left is not None and (isinstance(questions_left, bool) or not isinstance(questions_left, int) or questions_left < 0)):
            return Decision(False, "runtime budgets are invalid")
        applicable = {identifier: other for identifier, other in self.procedures.items() if outcome is None or other.applies_to in {"both", outcome}}
        if any(dependency not in applicable for dependency in procedure.depends_on):
            return Decision(False, "dependency does not apply to this outcome")
        missing = [dependency for dependency in procedure.depends_on if dependency not in self.completed]
        if missing:
            return Decision(False, "unfinished dependencies: " + ", ".join(missing))
        needed = {other.identifier for other in applicable.values() if other.required and not other.terminal and other.identifier not in self.completed}
        queue = list(needed)
        while queue:
            for dependency in self.procedures[queue.pop()].depends_on:
                if dependency not in self.completed and dependency not in needed:
                    needed.add(dependency)
                    queue.append(dependency)
        pending = [self.procedures[identifier] for identifier in needed if identifier != procedure.identifier]
        terminal_reserve = max([max(0, finish_reserve)] + [other.steps for other in applicable.values() if other.terminal and other.identifier not in self.completed])
        reserve = sum(other.steps for other in pending) + (0 if procedure.terminal else terminal_reserve)
        if procedure.terminal and pending:
            return Decision(False, "required process is unfinished", reserve)
        required_questions = sum(other.questions for other in pending)
        if questions_left is not None and procedure.questions + required_questions > questions_left:
            return Decision(False, "questions reserved for required process", reserve)
        if steps_left < procedure.steps + reserve:
            return Decision(False, "steps reserved for required process and finish", reserve)
        return Decision(True, "ready", reserve)

    def prioritize_work(self, work: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
        """Distinct strategy routing; caller supplies live tasks and relevance."""
        order = {kind: index for index, kind in enumerate(self.config.work_order)}
        return sorted(work, key=lambda task: (not bool(task.get("required")), -1 if task.get("kind") == "question" and isinstance(task.get("age"), int) and task["age"] >= 3 else order.get(str(task.get("kind")), len(order)), -float(task.get("benefit", 0))))

    def review_key(self, lines: Iterable[CartLine]) -> str:
        rows = sorted((line.item, line.identifier, line.sku, line.quantity) for line in lines)
        revisions = sorted((key, state.revision) for key, state in self.candidates.items())
        return hashlib.sha256(_stable((rows, self.requirement_revision, self.procedure_revision, revisions)).encode()).hexdigest()

    def cache_review(self, lines: Iterable[CartLine], *, passed: Any) -> bool:
        if passed is not True:
            return False
        self._reviews[self.review_key(lines)] = True
        return True

    def has_review(self, lines: Iterable[CartLine]) -> bool:
        return self._reviews.get(self.review_key(lines)) is True


__all__ = ["Assessment", "CandidateKey", "CandidateState", "CartLine", "Constraint", "Criterion", "Decision", "Measure", "ObjectiveEvidence", "POLICIES", "PolicyConfig", "Procedure", "Ranking", "StrategyEngine", "VoucherRule", "measure", "parse_amount"]
