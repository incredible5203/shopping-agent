"""Evidence-based question selection, independent of archived miner code.

Observed fields guide questions, never requirements. No product-kind registry,
learned winner coefficients or guessed hidden preference is stored here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable, Mapping


@dataclass
class ClarificationQuestion:
    identifier: str
    item: str
    field: str
    coverage: int
    distinct: int
    hinted: bool = False
    attempts: int = 0
    status: str = "unasked"
    response_source: str = ""


class ClarificationLedger:
    """One observed property per question, balanced across requested items."""

    def __init__(self) -> None:
        self.questions: dict[str, ClarificationQuestion] = {}
        self.asked_per_item: dict[str, int] = {}

    def register(self, identifier: str, item: str, field: str, records: Iterable[Mapping[str, Any]], *, hinted: bool = False) -> ClarificationQuestion | None:
        if not identifier or not item or not isinstance(field, str) or not field.strip():
            return None
        values = [record[field] for record in records if field in record and record[field] is not None]
        if not values:
            return None
        # Exact observed field names are not collapsed into guessed synonyms.
        same_field = next((q for q in self.questions.values() if q.item == item and q.field == field), None)
        previous = self.questions.get(identifier)
        if previous and (previous.item, previous.field) != (item, field):
            raise ValueError("a question identity cannot change its item or field")
        if same_field and same_field.identifier != identifier:
            return None
        distinct = len({json.dumps(value, sort_keys=True, ensure_ascii=False, default=str) for value in values})
        if previous:
            previous.coverage, previous.distinct = len(values), distinct
            previous.hinted = previous.hinted or hinted
            return previous
        question = ClarificationQuestion(identifier, item, field, len(values), distinct, hinted)
        self.questions[identifier] = question
        return question

    def ranked(self) -> list[ClarificationQuestion]:
        # A rare shopper hint precedes prevalence. Item fairness precedes
        # optional information gain. Each question gets one initial attempt.
        questions = [q for q in self.questions.values() if q.attempts == 0]
        return sorted(questions, key=lambda q: (not q.hinted, self.asked_per_item.get(q.item, 0), q.distinct < 2, -q.coverage, -q.distinct, q.identifier))

    def question_text(self, identifier: str) -> str:
        question = self.questions[identifier]
        return f"For requested item {question.item}, do you have a requirement for {question.field}? Please give the value or limit, or say you have no preference."

    def mark_asked(self, identifier: str) -> None:
        question = self.questions[identifier]
        question.attempts += 1
        question.status = "awaiting_response"
        self.asked_per_item[question.item] = self.asked_per_item.get(question.item, 0) + 1

    def record_response(self, identifier: str, status: str, source_id: str) -> None:
        question = self.questions[identifier]
        if not question.attempts or not source_id or status not in {"answered", "no_preference", "unhelpful"}:
            raise ValueError("a question needs its actual classified response")
        question.status, question.response_source = status, source_id

    def summary(self) -> list[dict[str, Any]]:
        return [{"id": q.identifier, "item": q.item, "field": q.field, "coverage": q.coverage, "distinct": q.distinct, "hinted": q.hinted, "attempts": q.attempts, "status": q.status, "response_source": q.response_source} for q in self.questions.values()]
