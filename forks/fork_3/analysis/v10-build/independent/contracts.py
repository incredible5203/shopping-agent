"""Synthetic shop contracts and expected wire effects, independent of the runtime."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Selector:
    label: str
    fields: dict
    buy: dict
    decline: dict
    optional: tuple = ()
    malformed: tuple = ()


def object_field(**properties):
    return dict(type="object", required=list(properties), properties=properties,
                additionalProperties=False)


REFERENCE = {"merchant_reference": "Bay 7 / XL-04", "locale": "en-US"}

ORDER = {"type": "string", "enum": ["purchase", "decline"],
         "description": "Choose purchase to order the cart or decline to leave without buying."}
GIFT = {"type": "boolean", "description": "Accept the gift wrapping option."}
PLACE = {"type": "boolean", "description": "True places the order. False ends without buying."}

SELECTORS = (
    Selector("plain", {"order_decision": ORDER},
             {"order_decision": "purchase"}, {"order_decision": "decline"}),
    Selector("nested", {"checkout": object_field(order_decision=ORDER),
                        "extras": object_field(accept_wrap=GIFT)},
             {"checkout": {"order_decision": "purchase"}, "extras": {"accept_wrap": False}},
             {"checkout": {"order_decision": "decline"}, "extras": {"accept_wrap": True}}),
    Selector("reverse", {"cancel_order": {
        "type": "boolean", "description": "True declines the order. False purchases the cart."}},
        {"cancel_order": False}, {"cancel_order": True},
        malformed=({"cancel_order": 0}, {"cancel_order": "false"})),
    Selector("default", {"extras": object_field(accept_wrap=GIFT),
                         "place_order": dict(PLACE, default=True)},
             {"place_order": True, "extras": {"accept_wrap": False}},
             {"place_order": False, "extras": {"accept_wrap": True}},
             optional=("place_order",),
             malformed=({"extras": {"accept_wrap": False}},
                        {"place_order": 1, "extras": {"accept_wrap": False}})),
    Selector("parallel", {"place_order": PLACE, "order_decision": ORDER},
             {"place_order": True, "order_decision": "purchase"},
             {"place_order": False, "order_decision": "decline"},
             malformed=({"place_order": True, "order_decision": "decline"},
                        {"place_order": False, "order_decision": "purchase"})),
)


@dataclass(frozen=True)
class Price:
    label: str
    instruction: str
    purchase: bool
    candles: int = 1
    reverse: bool = False
    candle: int = 17
    holder: int = 8
    receipt: tuple = ()


PRICES = (
    Price("plain", "", True),
    Price("exact", "Spend at most 25 cents total.", True),
    Price("over", "Spend at most 24 cents total.", False),
    Price("strict", "Keep the total under 25 cents.", False),
    Price("free", "My total budget is 0 cents.", True, candle=0, holder=0),
    Price("positive", "My total budget is 0 cents.", False, candle=1, holder=0),
    Price("both", "At most 17 cents for the candle and 25 cents in total.", True),
    Price("goal", "At most 16 cents for the candle and 25 cents in total.", False),
    Price("goal-reversed", "At most 16 cents for the candle and 25 cents in total.",
          False, reverse=True),
    Price("unrelated", "At most 8 cents for the holder and 25 cents in total.", True),
    Price("quantity", "Spend at most 41 cents total.", False, candles=2),
    Price("per-unit", "At most 17 cents per candle and 42 cents in total.", True, candles=2),
    Price("per-goal", "Spend at most 33 cents on both candles combined.", False, candles=2),
    Price("charge", "My total budget is 28 cents.", False, receipt=(("shipping_fee", 4),)),
    Price("charge-exact", "My total budget is 29 cents.", True, receipt=(("shipping_fee", 4),)),
    Price("discount", "My total budget is 23 cents.", True, receipt=(("discount", 2),)),
)


@dataclass(frozen=True)
class Consent:
    label: str
    reply: str
    model_approves: bool
    purchase: bool


CONSENT = (
    Consent("affirm", "Yes, place the order.", True, True),
    Consent("deny", "No, do not place this order.", False, False),
    Consent("misread", "No, do not place this order.", True, False),
    Consent("reduced", "Yes, but my new total budget is 24 cents.", True, False),
    Consent("still-fits", "Yes, go ahead as long as the total is at most 25 cents.", True, True),
    Consent("free-only", "Yes, but only if the total is 0 cents.", True, False),
)
