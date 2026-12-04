# Official rule check for the shared-grammar finding

Checked on December 4, 2026 against the official
[Code Requirements](https://oroagents.com/docs/miners/code-requirements).

The rules require meaningful independent logic, assess code and prompts
separately, and treat different hotkeys on the same coldkey as separate miners.
Substantial unpublished work and structural copying remain relevant; cosmetic
changes do not establish independence. They also explicitly distinguish ordinary
conversational parsing and request-budget parsing from suite-specific content.
No numerical acceptance threshold is published on that page.

Assessment inference: the reported shared constants and helper structure warrant
an architectural review, but do not alone prove rejection or a rule that every
shared regular expression must disappear. Conversely, low local overlap cannot
establish acceptance. The repair should improve general source accounting within
each independent architecture, rather than rename constants to change a metric.
No server submission or unpublished remote-history check was performed.
