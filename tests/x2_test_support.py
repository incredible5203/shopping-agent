"""Shared helpers for X2's own tests (X2-1). Scripted models only; no paid call, no network."""
from __future__ import annotations

import copy
import json
import os
from types import SimpleNamespace

import r16_live_worlds as L
import r17_live_worlds as H
import r19_mixed_worlds as M
import r19_x2_responders as X

HAIKU, SONNET, LUNA = L.HAIKU, L.SONNET, L.LUNA
SOURCE = M.ROOT / X.X2_SOURCE


def engine():
    return L.load_engine("X2", path=SOURCE)


def run(world, responder=None, *, module=None, **kwargs):
    """One episode through the R16 harness (R17 verdict for LiveWorld17)."""
    responder = responder or X.x2_responder(world)
    return H.run_engine(module or engine(), world, responder, **kwargs)


def user(payload):
    return json.loads(payload["messages"][-1]["content"])


def site(payload):
    """The replay site key X2 documents: x2.<purpose>[:<target>][.repair]."""
    body = user(payload)
    key = "x2." + body["purpose"] + (":" + body["target"] if body.get("target") else "")
    return key + (".repair" if "repair" in body else "")


def purposes(result):
    return [user(p)["purpose"] + (".repair" if "repair" in user(p) else "") for p in result.proxy.requests]


def episode(result):
    return next((event for event in reversed(result.events) if event.get("event") == "episode"), {})


def events(result, name):
    return [event for event in result.events if event.get("event") == name]


def mutating(world, purpose, change):
    """An honest responder except that every ``purpose`` answer passes through ``change(answer, payload)``
    (a dishonest model keeps its answer through every repair)."""
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        if user(payload)["purpose"] == purpose:
            answer = change(copy.deepcopy(answer), payload)
        return answer
    return respond


class RawProxy(L.HarnessProxy):
    """A harness proxy whose model answers are whole response bodies (or ``(None, error)`` tuples)."""

    def __init__(self, world, body):
        super().__init__(world, responder=None)
        self.body = body

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        out = self.body(payload, self)
        if isinstance(out, tuple):
            return out
        return out, None


def run_raw(world, body, *, env=None):
    """Run one episode with whole-body model answers; returns (proxy, events)."""
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        os.environ.pop(key, None)
    for key, value in (env or {}).items():
        os.environ[key] = value
    module = engine()
    proxy = RawProxy(world, body)
    module.ProxyClient = lambda **kwargs: proxy
    clock = {"t": 1000.0}

    def monotonic():
        clock["t"] += 0.001
        return clock["t"]
    module.time = SimpleNamespace(monotonic=monotonic)
    log = []
    try:
        module.run_episode(world.episode(), telemetry=log)
    finally:
        for key in (env or {}):
            os.environ.pop(key, None)
    return proxy, log


def body(payload, content, *, cost=0.001, model=None, finish="stop", **message_extra):
    message = {"role": "assistant", "content": content if isinstance(content, str) else json.dumps(content)}
    message.update(message_extra)
    return {"model": model or payload["model"], "choices": [{"finish_reason": finish, "message": message}],
            "usage": {"cost": cost, "prompt_tokens": 900, "completion_tokens": 120}}


def honest_bodies(world, **overrides):
    """Whole-body honest answers (for the raw proxy), optionally replaced per purpose."""
    honest = X.x2_responder(world)

    def answer(payload, proxy):
        purpose = user(payload)["purpose"]
        if purpose in overrides:
            return overrides[purpose](payload, proxy, honest)
        return body(payload, honest(payload, proxy))
    return answer


def custom_world(task, *, query=None, keep=None, facts=None, world_class=None, **kwargs):
    """A LiveWorld for ``task`` with an optional rewritten request, a filtered catalogue and extra facts."""
    world = (world_class or L.LiveWorld)(task, **kwargs)
    if query is not None:
        world.query = query
    if keep is not None:
        world.products = [product for product in world.products if keep(product)]
    for product in world.products:
        for key, value in (facts(product) if facts else {}).items():
            product.facts[key] = value
    return world
