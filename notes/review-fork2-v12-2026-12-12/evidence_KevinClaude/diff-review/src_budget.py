    @property
    def broke(self) -> bool:
        return self.env.broke

    def left(self) -> int:
        return self.max_steps - self.step

    def clock(self) -> float:
        return time.monotonic() - self.started

    def model_room(self) -> float:
        return self.limits.task_seconds - self.limits.time_margin - self.clock()

    def rushed(self) -> bool:
        pace = self.env.spent / self.env.count if self.env.count else 1.0
        return self.model_room() <= self.limits.rush_calls * max(pace, self.limits.pace_floor)

    def msgs_free(self) -> int:
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs) - self.held

    def tail(self) -> int:
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def heavy_guess(self, prompt: str) -> float:
        paid, chars = self.model_paid.get(HEAVY) or (0.0, 0)
        return max(self.limits.heavy_room, paid / chars * len(prompt)) if chars else self.limits.heavy_room

    def judges(self, limit: float | None=None) -> list[str]:
        if limit is None:
            limit = self.limits.spend_soft
        if self.cost <= limit and self.cost + self.limits.heavy_room <= self.limits.spend_hard:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= self.limits.spend_hard else []

    def where(self) -> str:
        return self.scope[0] + ('>' + self.scope[-1] if len(self.scope) > 1 else '') if self.scope else ''

    def think(self, kind: str, messages: list[dict[str, Any]], models: list[str] | None=None, max_tokens: int | None=None, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        call = CALLS[kind]
        for model in call.models if models is None else models:
            if self.calls >= self.limits.all_calls:
                return None
            if self.model_room() < self.limits.call_floor:
                self.trace.append({'kind': 'late_call_skipped', 'at': round(self.clock(), 1)})
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(kind, model, messages, call.tokens if max_tokens is None else max_tokens, tools)
                if message is not None:
                    return message
                passing = status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)
                if not passing or tries >= (1 if status in (None, 408) else len(self.limits.waits)) or self.waited + self.limits.waits[tries] > self.limits.wait_total:
                    break
                if self.model_room() - self.limits.waits[tries] * self.limits.wait_stretch < self.limits.call_floor:
