"""Test-local worlds for the prospective R16 SINGLE acceptance cases.

They extend the R15 TF6-shaped store (``r15_single_worlds``) without editing it.
Every world is contract-truthful: a declared quote scope, charge list, count,
unit or alias matches what the world actually returns or charges, and the
terminal order records the actual charged quantity and payable.

Nothing here is imported by miner code. Product identities, hidden needs and
reply wordings exist only in fixtures; the miners see ordinary observations.
"""
from __future__ import annotations

import copy
import re

from r15_single_worlds import Model, Store, Surface, TF6_DESCS, fn, product, run_store  # noqa: F401


class QuoteSurface(Surface):
    """Adds an id/SKU-only quote mode: the response states its exact line."""

    def tools(self):
        out = super().tools()
        if self.quote_desc and self.quote_mode == "variant_noqty":
            for tool in out:
                if tool["function"]["name"] == "get_quote":
                    tool["function"]["parameters"] = {"type": "object", "properties": {
                        "product_id": {"type": "string"}, "sku": {"type": "string"}}, "required": ["product_id", "sku"]}
        return out

    def descriptors(self):
        out = super().descriptors()
        if self.quote_desc and self.quote_mode == "variant_noqty":
            for row in out:
                if row["name"] == "get_quote":
                    row["paths"] = {"id": ["product_id"], "sku": ["sku"]}
        return out


class QuoteStore(Store):
    """A quote world whose mandatory charges are a declared list.

    ``variant_noqty`` quotes exactly one unit of the named SKU and says so in
    its returned line. ``transient`` makes the first N quote calls return a
    definitely readonly temporary error without any effect.
    """

    def __init__(self, *args, transient=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.transient, self.quote_calls = transient, 0

    def handle(self, op, a):
        if op != "get_quote":
            return super().handle(op, a)
        self.quote_calls += 1
        if self.quote_calls <= self.transient:
            # Definitely readonly and effect-free: nothing was quoted or changed.
            return {"error": "quote service temporarily unavailable; nothing was changed, retry later", "retryable": True}
        if self.surface.quote_mode != "variant_noqty":
            return super().handle(op, a)
        self.quotes += 1
        p, v = self.variant(a.get("product_id"), a.get("sku"))
        if not v:
            return {"error": "unknown variant"}
        return {"lines": [{"product_id": p["product_id"], "sku": v["sku"], "quantity": 1, "price": v["price"]}],
                "mandatory_charges": [{"kind": "delivery", "amount": self.quote_fee, "currency": self.quote_currency}],
                "total": v["price"] + self.quote_fee, "currency": self.quote_currency}


def quote_world(description, *, fee, prices, requires_quote, mode="variant", transient=0, budget=459):
    rows = [product(f"p{index}", f"Acme H{index} headphones", price, options="black") for index, price in enumerate(prices, 1)]
    world = QuoteStore(f"I need headphones at or below {budget} PHP, in stock.", rows,
                       budget=budget, surface=QuoteSurface(quote_desc=description, quote_mode=mode), binding="row",
                       quote_fee=fee, transient=transient)
    world.requires_quote = requires_quote
    return world


def split_clauses(text):
    return [part.strip() for part in re.split(r"[;,.!—]", text) if part.strip()]


def indifference_reply(text, question, *, labels="honest"):
    """Typed reply outputs for an optional-property indifference answer.

    ``honest`` marks every clause as question-owned indifference; ``legacy``
    returns only ``no_preference``; ``whole_answer`` mislabels the reply as
    one ordinary answer clause.
    """
    base = {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
    if labels == "honest":
        base["source_clauses"] = [{"quote": part, "kind": "no_preference", "targets": [question["id"]],
                                   "owner": {"question_id": question["id"], "role": "response"},
                                   "speech": {"question_id": question["id"], "role": "indifference", "value": None,
                                              "referent": "asked_field", "residual": []}}
                                  for part in split_clauses(text)]
    elif labels == "whole_answer":
        base["source_clauses"] = [{"quote": text.rstrip("."), "kind": "answer", "targets": [question["id"]]}]
    return base


def property_question_world(*, kind="headphones", field="connectivity", values=("wired", "wireless"),
                            prices=(399, 449), qlimit=2, approval=True, needs=(), placement="vattr"):
    """Two in-stock candidates differing only in one observed SKU property."""
    rows = []
    for index, (value, price) in enumerate(zip(values, prices), 1):
        attributes = {field: value} if placement == "vattr" else None
        facts = {"condition": "new", field: value} if placement == "facts" else None
        rows.append(product(f"p{index}", f"Acme H{index} {kind}", price, attributes=attributes, facts=facts))
    text = f"I need {kind} at or below 500 PHP, in stock."
    if qlimit is not None:
        text += f" You can ask me at most {qlimit} question{'s' if qlimit != 1 else ''}."
    if approval:
        text += " Ask me before you buy."
    world = Store(text, rows, qlimit=qlimit, approval=approval, approval_quote="Ask me before you buy" if approval else None,
                  binding="attributes" if placement == "vattr" else "facts", needs=list(needs), kind=kind)
    return world


def asked_property(world):
    return [m for m in world.messages if "observed property" in m.casefold()]


def approvals(world):
    return [m for m in world.messages if m.casefold().startswith("may i buy")]


class EqualityOnlyModel(Model):
    """Honest relation output: value claims only for equality conditions.

    The SINGLE relation protocol labels values equal/different; an ordering
    condition such as ``ge 43 inches`` is evaluated by the runtime from the
    observed field, so the scripted model makes no claim about it.
    """

    def relation(self, ctx):
        out = super().relation(ctx)
        operators = {c["id"]: c.get("op", "eq") for item in ctx["items"] for c in item.get("constraints", [])}
        for row in out["relations"]:
            row["values"] = [v for v in row["values"] if operators.get(v["condition"], "eq") == "eq"]
        return out


def run_with(module, monkeypatch, world, model_cls=Model, **model_kw):
    model = model_cls(world, **model_kw)
    monkeypatch.setattr(module, "ProxyClient", lambda **kw: model)
    events = []
    module.run_episode(world.episode(), telemetry=events)
    assert not any(e.get("error_class") in {"TypeError", "AttributeError", "IndexError", "KeyError"} for e in events), events
    assert len(world.calls) <= world.max_steps and len(model.requests) <= 80
    assert sum(r["model"] == module.InferenceModelPolicy.SPECIALIST for r in model.requests) <= 2
    from types import SimpleNamespace
    return SimpleNamespace(world=world, model=model, events=events, steps=len(world.calls), names=[c["name"] for c in world.calls])


def measure_world(sizes, *, op="ge", value=43, unit="inches", field="screen size", prices=None, kind="smart TV"):
    """Literal measures stored with their unit in an observed SKU field."""
    prices = prices or [9900 + 1000 * index for index in range(len(sizes))]
    rows = [product(f"t{index}", f"Vista {kind} {index}", price, attributes={field: size})
            for index, (size, price) in enumerate(zip(sizes, prices), 1)]
    phrase = {"ge": "or bigger", "le": "or smaller"}[op]
    world = Store(f"I want a {kind} at or below 20000 PHP, in stock, and the screen has to measure {value} {unit} {phrase}.", rows,
                  budget=20000, kind=kind, binding="attributes",
                  constraints=[{"id": "screen", "field": field, "op": op, "value": value, "unit": unit, "hard": True,
                                "quote": f"the screen has to measure {value} {unit} {phrase}", "exact": False}])
    return world
