"""Evidence-based question selection, independent of archived miner code.

Observed fields guide questions, never requirements. No product-kind registry,
learned winner coefficients or guessed hidden preference is stored here.
"""
from __future__ import annotations

import json
import re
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
    item_label: str = ""
    field_label: str = ""
    comparison_related: bool = False
    retry_authorized: bool = False


class ClarificationLedger:
    """One observed property per question, balanced across requested items."""

    def __init__(self, family: str = "mixed_adaptive") -> None:
        self.questions: dict[str, ClarificationQuestion] = {}
        self.asked_per_item: dict[str, int] = {}
        self.family = family

    @staticmethod
    def readable(value: str) -> str:
        """Change typography only; retain every observed property qualifier."""
        return " ".join(re.sub(r"([a-z])([A-Z])", r"\1 \2", value).replace("_", " ").split())

    def register(self, identifier: str, item: str, field: str, records: Iterable[Mapping[str, Any]], *, hinted: bool = False, item_label: str = "", field_label: str = "", display_evidence: Iterable[str] = (), comparison_related: bool = False) -> ClarificationQuestion | None:
        if not identifier or not item or not isinstance(field, str) or not field.strip():
            return None
        values = [record[field] for record in records if field in record and record[field] is not None]
        if not values:
            return None
        evidence = [text for text in display_evidence if isinstance(text, str)] if not isinstance(display_evidence, str) else [display_evidence]
        def display(value, *, exact_field=False):
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > 120:
                return ""
            value = value.strip()
            mechanical = exact_field and self.readable(value).casefold() == self.readable(field).casefold()
            return value if mechanical or any(value in text for text in evidence) else ""
        item_display, field_display = display(item_label), display(field_label, exact_field=True)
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
            previous.item_label = item_display or previous.item_label
            previous.field_label = field_display or previous.field_label
            previous.comparison_related = previous.comparison_related or comparison_related is True
            return previous
        question = ClarificationQuestion(identifier, item, field, len(values), distinct, hinted)
        question.item_label, question.field_label = item_display, field_display
        question.comparison_related = comparison_related is True
        self.questions[identifier] = question
        return question

    def can_ask(self, identifier: str) -> bool:
        question = self.questions.get(identifier)
        return bool(question and (question.attempts == 0 or question.attempts == 1 and question.retry_authorized and question.status == "unhelpful"))

    def allow_retry(self, identifier: str, source_id: str) -> bool:
        """Authorize one rephrasing of an actual unhelpful response, never more.

        The live guard still reserves questions, steps and mandatory duties
        before this optional action is executed. Registration alone cannot
        authorize a retry or resolve the unanswered requirement.
        """
        question = self.questions.get(identifier)
        if not question or question.attempts != 1 or question.status != "unhelpful" or not source_id or source_id != question.response_source:
            return False
        question.retry_authorized = True
        return True

    def ranked(self) -> list[ClarificationQuestion]:
        # A rare shopper hint precedes prevalence. Item fairness precedes
        # optional information gain. A comparison field gets extra priority
        # only in the optimization family and only when supplied at runtime.
        questions = [q for q in self.questions.values() if self.can_ask(q.identifier)]
        return sorted(questions, key=lambda q: (not q.hinted, self.asked_per_item.get(q.item, 0), self.family == "multi_optimizer" and not q.comparison_related, q.distinct < 2, -q.coverage, -q.distinct, q.identifier))

    def question_text(self, identifier: str) -> str:
        question = self.questions[identifier]
        item = question.item_label or "the requested item"
        field = question.field_label or self.readable(question.field)
        if question.attempts:
            return f"For {item}, what {field} would work for you? A value or limit is enough; you can also say you have no preference."
        return f"For {item}, do you have a requirement for {field}? Please give the value or limit, or say you have no preference."

    def mark_asked(self, identifier: str) -> None:
        if not self.can_ask(identifier):
            raise ValueError("a property question needs a fresh attempt or one explicit retry")
        question = self.questions[identifier]
        question.attempts += 1
        question.retry_authorized = False
        question.status = "awaiting_response"
        self.asked_per_item[question.item] = self.asked_per_item.get(question.item, 0) + 1

    def record_response(self, identifier: str, status: str, source_id: str) -> None:
        question = self.questions[identifier]
        if not question.attempts or not source_id or status not in {"answered", "no_preference", "unhelpful"}:
            raise ValueError("a question needs its actual classified response")
        question.status, question.response_source = status, source_id
        question.retry_authorized = False

    def summary(self) -> list[dict[str, Any]]:
        return [{"id": q.identifier, "item": q.item, "field": q.field, "item_label": q.item_label, "field_label": q.field_label or self.readable(q.field), "coverage": q.coverage, "distinct": q.distinct, "hinted": q.hinted, "comparison_related": q.comparison_related, "attempts": q.attempts, "status": q.status, "response_source": q.response_source, "retry_authorized": q.retry_authorized} for q in self.questions.values()]
