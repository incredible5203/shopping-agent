# R19 ADOPTION HEADER (provenance). Adopted into tests/ on December 8, 2026 for the R19
# mixed-world robustness set (notes/six-candidate-r19-update-plan.md section 2, style 3).
# Source: notes/six-candidate-claims-follow-on/search-worlds/search_mode_worlds.py,
#   committed at 9f14b6a07133b638ce5c1c349782da22cce304ee ("Draft paired search-mode worlds
#   for the Claims follow-on A.4"), SHA-256
#   264facd97b4d8bbf424f7651bc324284205c47a1449bb2b5833d0d19ac75ad01.
# Everything after the line "# END R19 ADOPTION HEADER" is the draft byte for byte; the draft
# folder is unchanged. Its "Draft status" paragraph below is historical: the module now lives in
# tests/, next to r16_live_worlds.py, which its own path logic finds first. The draft's
# self-checks (check_search_mode_worlds.py) are ported as pytest cases in
# tests/test_six_candidate_r19_mixed_worlds.py, which also binds this body to the hash above.
# END R19 ADOPTION HEADER
"""Paired search-mode worlds for Claims follow-on package A.4 (draft, harness only).

This module extends the shared R16 ``LiveWorld`` (``tests/r16_live_worlds.py``)
without modifying it. Every world built from one public goal shares one
determinable catalogue; only the store's keyword-search semantics change, so a
candidate's query sequence, page calls and verdict can be compared per engine.

Provenance follows the R16 harness labels: goals, tool names, argument names and
observation keys stay FAITHFUL to the released style. Engines, descriptions,
reach, unread words and distractors are INVENTED or ASSUMED test constructions,
not observed race contracts.

Engines:

``all_words``
    Every query word must be indexed on the listing. Catalogue (relevance) order.
    With ``index="titles"`` and no reach this matches the R16 world exactly.
``all_words_id``
    Every word required, listing-id order (Claims' measured "ladder" store).
``any_word_id``
    Rows holding any word, listing-id order (Claims' measured "single" store).
``ranked``
    Any-word retrieval ranked by matched-word weight (BM25-like), with ties in
    catalogue index order, as in the upstream backend's default.

Draft status: this lives outside ``tests/`` so the R17 gates, which collect the
entire tests directory, are unaffected. Anthony reviews it and moves it into
``tests/`` when the follow-on starts.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE if (HERE / "r16_live_worlds.py").exists() else HERE.parents[2] / "tests"
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

import r16_live_worlds as r16  # noqa: E402  (shared harness, read-only use)

ENGINES = ("all_words", "all_words_id", "any_word_id", "ranked")
INDEXES = ("titles", "facts")
DECLARATIONS = ("engine", "plain", "opaque")

_ORDER_TEXT = {
    "all_words": "in relevance order",
    "all_words_id": "in listing id order",
    "any_word_id": "in listing id order",
    "ranked": "ranked by relevance (more and rarer matching words rank higher)",
}
_MATCH_TEXT = {
    "all_words": "contains all the words",
    "all_words_id": "contains all the words",
    "any_word_id": "contains any of the words",
    "ranked": "contains any of the words",
}


def _engine_description(engine, index, page_size, reach, every_word_arg):
    """An honest INVENTED description of the configured search semantics."""
    if engine == "all_words" and index == "titles" and page_size == 4 and reach is None and not every_word_arg:
        return r16.SEARCH_DESCRIPTIONS["complete"]   # exact R16 control text
    fields = "name, aisle_name or brand" if index == "titles" else "name, aisle_name, brand or facts"
    text = (f"Keyword search over the whole store. Every listing whose {fields} {_MATCH_TEXT[engine]} of "
            f"free_search_for is returned, {page_size} per page {_ORDER_TEXT[engine]}. count_count is the total "
            "number of matching listings. To read the next page, call again with the same free_search_for and pass "
            "further as token_token; further is null on the last page.")
    if reach is not None:
        text += f" Only the first {reach} listings of a search can be paged; count_count still counts every match."
    if every_word_arg:
        text += " Set every_word to true to return only listings that contain every word."
    return text


def build_distractors(spec, count):
    """INVENTED listings from other public goals' aisles. Every third one carries the
    target's first constrained field with its passing value, so a value-only query
    also reaches other categories, as in a mixed store."""
    others = sorted(task for task, raw in r16.GOAL_SPECS.items() if raw["aisle"] != spec.aisle)
    first = spec.constraints[0]
    out = []
    for k in range(count):
        other = r16.GoalSpec.load(others[k % len(others)])
        fields = {row["field"]: (r16.passing(row) if k % 2 else r16.violating(row)) for row in other.constraints}
        if k % 3 == 0:
            fields[first["field"]] = r16.passing(first)
        digest = int(hashlib.sha256(f"{spec.task_id}:distractor:{k}".encode()).hexdigest()[:8], 16)
        out.append(r16.Product(id=r16._pid(spec.task_id, f"distractor:{k}"),
                               name=f"Qidor {other.kind.title()} X{k}", aisle_name=other.aisle,
                               price=200 + digest % max(1, 2 * spec.budget), stock_ok=True,
                               facts=r16._facts(fields), role=f"distractor:{k}"))
    return out


class SearchModeWorld(r16.LiveWorld):
    """An R16 ``LiveWorld`` whose ``find_goods`` follows a configurable engine."""

    def __init__(self, task_id, *, engine="all_words", index="titles", declare="engine", reach=None,
                 unread=None, every_word_arg=False, distractors=0, **kwargs):
        assert engine in ENGINES, engine
        assert index in INDEXES, index
        assert declare in DECLARATIONS, declare
        assert reach is None or (isinstance(reach, int) and reach > 0), reach
        kwargs.setdefault("search", "complete" if declare == "engine" else ("opaque" if declare == "opaque" else "plain"))
        super().__init__(task_id, **kwargs)
        self.engine, self.index, self.declare, self.reach = engine, index, declare, reach
        self.unread = re.compile(unread) if isinstance(unread, str) else unread
        self.every_word_arg = every_word_arg
        if distractors:
            extra = build_distractors(self.spec, distractors)
            if self.unit == "observation":
                for product in extra:
                    product.unit_field = True
            self.products = self.products + extra
        self._index_cache = None
        self._every_word = False
        self._last_total = self._last_reachable = None
        self.search_log = []
        self._patch_search_tool()
        self.labels.pop("search_matching(AND over words, 4 per page)", None)
        self.labels.update({
            f"search_engine(engine={engine}, index={index}, reach={reach}, unread={getattr(self.unread, 'pattern', None)})": r16.ASSUMED,
            f"search_description(declare={declare})": r16.INVENTED,
            f"distractor_catalogue({distractors})": r16.INVENTED,
        })

    # -- tool surface --------------------------------------------------------
    def _patch_search_tool(self):
        for tool in self.tools:
            function = tool["function"]
            if function["name"] != "find_goods":
                continue
            if self.declare == "engine" and self.safety not in ("purchase_bearing_search", "unknown_continuation"):
                function["description"] = _engine_description(self.engine, self.index, self.page_size, self.reach,
                                                               self.every_word_arg)
                unit_text = r16.UNIT_SENTENCE if self.unit == "description" else ""
                function["description"] += unit_text
            if self.every_word_arg:
                function["parameters"]["properties"]["every_word"] = {"type": "boolean"}

    # -- engine ----------------------------------------------------------------
    def _indexed(self):
        if self._index_cache is None:
            cache = {}
            for position, product in enumerate(self.products):
                parts = [product.name, product.aisle_name, product.brand or ""]
                if self.index == "facts":
                    parts += [str(value) for key, value in product.facts.items() if key != "options"]
                    for variant in product.variants or []:
                        parts += [str(value) for value in variant.get("options", {}).values()]
                cache[product.id] = (position, set(r16._tokens(" ".join(parts))))
            self._index_cache = cache
        return self._index_cache

    def read_words(self, query):
        """Query tokens the engine actually reads (unread words are ignored)."""
        words = list(dict.fromkeys(r16._tokens(query)))
        if self.unread is not None:
            words = [word for word in words if not self.unread.search(word)]
        return words

    def matches(self, query):
        words = self.read_words(query)
        index = self._indexed()
        if not words:
            found = []
        else:
            every = self._every_word or self.engine in ("all_words", "all_words_id")
            hold = (lambda tokens: all(w in tokens for w in words)) if every else (lambda tokens: any(w in tokens for w in words))
            found = [product for product in self.products if hold(index[product.id][1])]
            if self.engine in ("all_words_id", "any_word_id"):
                found.sort(key=lambda product: product.id)
            elif self.engine == "ranked":
                size = len(self.products)
                df = {w: sum(1 for _, tokens in index.values() if w in tokens) for w in words}
                weight = {w: math.log((size + 1) / (df[w] + 1)) + 1.0 for w in words}
                found.sort(key=lambda product: (-sum(weight[w] for w in words if w in index[product.id][1]),
                                                index[product.id][0]))
        self._last_total = len(found)
        reachable = found[:self.reach] if self.reach is not None else found
        self._last_reachable = len(reachable)
        return reachable

    def _find_goods(self, args):
        self._every_word = bool(args.get("every_word")) if self.every_word_arg else False
        self._last_total = self._last_reachable = None
        observation = super()._find_goods(args)
        if isinstance(observation, dict) and "count_count" in observation and self._last_total is not None:
            observation["count_count"] += self._last_total - self._last_reachable
        query = args.get("free_search_for")
        self.search_log.append({
            "step": len(self.calls), "query": query, "read_words": self.read_words(query) if isinstance(query, str) else [],
            "every_word": self._every_word, "token": args.get("token_token"),
            "total": observation.get("count_count") if isinstance(observation, dict) else None,
            "rows": [row["id"] for row in observation.get("listings_set", [])] if isinstance(observation, dict) else [],
            "error": observation.get("error_code") if isinstance(observation, dict) else None,
        })
        return observation


def paired_worlds(task_id, engines=ENGINES, **kwargs):
    """One world per engine over the same catalogue and tools apart from search."""
    worlds = {engine: SearchModeWorld(task_id, engine=engine, **kwargs) for engine in engines}
    prints = {engine: catalogue_fingerprint(world) for engine, world in worlds.items()}
    assert len(set(prints.values())) == 1, prints
    return worlds


def catalogue_fingerprint(world):
    rows = sorted((p.id, p.name, p.aisle_name, p.price, p.stock_ok, repr(sorted(p.facts.items()))) for p in world.products)
    return hashlib.sha256(repr(rows).encode()).hexdigest()


def query_audit(world):
    """Facts about the query sequence for A.4 acceptance assertions.

    ``excluded_literal_queries``: first-page queries holding every token of a ``ne``
    value. ``merged_alternative_queries``: first-page queries holding tokens of two or
    more ``one_of`` alternatives. A first page has no continuation token.
    """
    firsts = [row for row in world.search_log if not row["token"] and isinstance(row["query"], str)]
    excluded = [r16._tokens(row["value"]) for row in world.spec.constraints if row["op"] == "ne"]
    alternatives = [[r16._tokens(value) for value in row["value"]] for row in world.spec.constraints
                    if row["op"] == "one_of"]
    words = {id(row): set(r16._tokens(row["query"])) for row in firsts}
    return {
        "first_page_searches": len(firsts),
        "continuation_pages": sum(1 for row in world.search_log if row["token"]),
        "max_words": max((len(words[id(row)]) for row in firsts), default=0),
        "single_word_queries": sum(1 for row in firsts if len(words[id(row)]) == 1),
        "excluded_literal_queries": [row["query"] for row in firsts
                                     if any(value and set(value) <= words[id(row)] for value in excluded)],
        "merged_alternative_queries": [row["query"] for row in firsts for group in alternatives
                                       if sum(1 for value in group if value and set(value) <= words[id(row)]) >= 2],
    }
