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

    def heavy_guess(self, prompt: str, kind: str='') -> float:
        return max(self.limits.heavy_room, self.call_guess(HEAVY, [{'role': 'user', 'content': prompt}], kind))

    def call_guess(self, model: str, messages: list[dict[str, Any]], kind: str='') -> float:
        rate = self.in_rate.get(model) or IN_PRIOR.get(model, HEAVY_CHAR)
        seen = [v for (m, k), v in self.out_seen.items() if m == model and k == kind]
        out = max(seen) if seen else max([OUT_PRIOR.get(model, OUT_PRIOR_OTHER)] + [v for (m, _), v in self.out_seen.items() if m == model])
        return (_chars(messages) * rate + out) * GUESS_MARGIN

    def heavy_plan_fits(self, prompt: str) -> bool:
        guess = self.call_guess(HEAVY, [{'role': 'user', 'content': prompt}], 'plan')
        room = max(0, self.left()) * STEP_ROOM
        if self.cost + guess + room <= self.limits.spend_hard:
            return True
        self.trace.append({'kind': 'plan_light', 'cost': round(self.cost, 4), 'guess': round(guess, 4), 'loop_room': round(room, 4)})
        return False

    def fits(self, model: str, messages: list[dict[str, Any]], kind: str='') -> bool:
        guess = self.call_guess(model, messages, kind)
        if self.cost + guess <= self.limits.spend_hard:
            return True
        self.trace.append({'kind': 'spend_skip', 'model': model, 'cost': round(self.cost, 4), 'guess': round(guess, 4)})
        return False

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
            if not self.fits(model, messages, kind):
                continue
            self.calls += 1
            tries = 0
