# Sixth SINGLE implementation repair

Both independent SINGLE implementations now use the same-call interpretation's
question-local semantic role before the old courtesy fallback. They retain the
FSM (`verification_fsm.v9`) and obligation graph (`obligation_graph.v7`) as
separate controllers. This is a source implementation record, not a race score,
submission, model comparison or promotion of either candidate.

## Representation and ownership

The existing current-format `source_clauses` and `owner` adapters remain valid.
A minimal answer node must bind the live question through its target/owner,
with an actual Boolean answer quoting the complete real response. A contextual
node depends on an actual committed change; optional indifference is bound to
an actual observed-property question and its field. These roles enter a new
FSM ownership gate or graph proof edge before the courtesy fallback. They do
not create new product facts, shopping preferences or purchase authority.

The existing interpretation prompt additionally describes optional
`speech:{question_id,role,value,referent,residual}` records. A decision identifies
the proposal and actual Boolean; indifference identifies the asked field and a
null value; context identifies a previous item and a null value. Unknown roles,
nonempty residuals, wrong question/referent/value, conflicting answer direction,
unbound dependencies, invalid occurrence spans and duplicate source nodes do
not fall back to successful courtesy recognition. This adds no model call,
provider, reasoning mode, independent verifier or confidence vote.

The positive source relation is compositional: speaker/stance, speaker action
with a deictic proposal object, addressed personal evaluation, hortative action,
or a proposal purchase act. The model supplies the interpretation; the controller
checks its live referent and permitted argument footprint. Known courtesy
sentences are not a prerequisite on that path. An isolated unknown noun is not
a discourse atom. A small grammatical discourse class can accompany a separate
actual proposal act; it cannot clear nominal siblings by itself.

Each segment still needs its own owner. Generic answer completeness, a broad
quote, another segment's committed scalar, and a fabricated complete speech
record cannot consume a new nominal object, quantity, procedure, imperative,
conditional qualifier or opaque residual. The existing independent material
parser applies to the new positive role paths too. In particular a copular
prior-item context such as "the old one is required" cannot bypass that gate.
Question/proposal/fact polarity, retained NOT/OR structure, fresh prices/quotes,
stock, approval epochs, mandatory finishing reserves and unchanged-root recovery
were preserved.

Present-tense prior-item context now discharges its own explanation of an actual
update. A new candidate, future requirement, extra noun object or adjacent duty
is left unresolved. Optional indifference supports negated personal preference
states tied to the asked field; an explicit positive preference cannot be
converted to indifference by `no_preference:true`. Optional indifference grants
no purchase permission and withdraws no existing condition.

## Literal money-unit boundary

A separate actual-entrypoint probe confirmed a reply-unit bug: both sources
silently treated source `CREDITS` as actual `credits` when replacing the cap.
The comparator and source-owner patterns now scope case-insensitivity to the
operator words, keeping the literal unit operand case-sensitive, and compare
decoded money units exactly. No exchange rate, alias or broader payable/stock
rewrite was added.

Before the fix, both exact and mismatched source units bought the cheaper item
in two messages. After the fix, an all-Yes shopper can still buy following four
real messages: explicit withdrawal of the mismatched condition, explicit
confirmation of the corrected literal unit, and fresh purchase approval. That
is new shopper authority, not silent normalization. The adverse entrypoint
fixture refuses those recovery permissions and must not purchase.

When the real source itself says the exact valid `credits` cap but the decoder
says `CREDITS`, S0 can independently retain the source-proven tighter cap through
its condition parser despite rejecting the decoded revision. S1 can instead
stop conservatively. Neither outcome authorizes changing a real source unit.

## Evidence and validation

The new [actual-entrypoint tests](../../tests/test_single_r6_remediation.py)
exercise both sources, the published current adapter, owner adapter and richer
records; published R12 approvals/requirements/refusals; contextual metamorphic
approvals and opposite-polarity/duty siblings; optional preference and scope;
present-tense context, missing labels and dishonest complete records; exact
unit case; and stable recovery at 30/45 steps. Existing tests were not edited.

The unchanged published-fixture replay records 136 episodes in
[single/frozen-entrypoints.json](single/frozen-entrypoints.json):

- R11: 12/12 direct approvals per source.
- R12: 12/12 direct approvals per source under both current-format and owner
  metadata, versus the assessed 3/12. Each uses one actual message.
- All 40 Q03 minimal pairs buy the intended r03 in two messages or cheapest r07
  in three messages, including the original no-preference wording, both Wi-Fi
  spellings, and the original approval wording. No withdrawal was needed.
- All 16 property-factorial episodes buy r03 in two messages, including the
  actual present-tense explanation, terse/published final approval and omitted
  or scoped ownership metadata.
- All eight historical root controls preserve the former message/withdrawal
  counts: Q04 S0 4/1 and S1 2/1; Q08b S0 5/2 and S1 4/2 at both 30/45 steps.
  The two Q08b withdrawals belong to distinct condition/revision roots.

The final hash-bound source gate is
[single/final-family-source2.json](single/final-family-source2.json), with raw
stdout/JUnit hashes, exact before/after source and selected-test hashes, actual
command/environment, counts and policy AST comparison against `cdfa78b`.
The final source family/parity gate passed **2699 tests**, with **329 deselected**
and no failures (including **352** new R6 entrypoint cases). Its before/after
input hashes are identical. The separate implementation policy classes are unchanged. The parent records
generated-artifact builds, full suite results and repository preservation.

Intermediate evidence is retained, including the six missing-evaluation-frame
failures in increment1, the incorrect new-test expectation of two rather than
three total root-fixture messages in increment3, and the initial incorrect
assertion that an independently source-proven valid cap must always be discarded
when the decoder's unit is wrong in increment5. The passing historical
intermediate gate was 2685 passed/329 deselected. The first hash-bound gate was
superseded by the final material-context guard and its adverse twin; its input
stability record is not a final-source validation. Exact commands and output
locations are recorded in [single/commands.md](single/commands.md).

## Frozen source inventory

| Input | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| `implementations/single_precision/agent.py` | 287087 | `9ec66f82b37d14c6a7774a5337cc3f518c678833c964045bd8efcbeacc9bbce6` |
| `implementations/single_precision/alternate.py` | 208566 | `86361b388d51e09e60f57b9029adca281dd49ba05e2709d5b82b383105f9823f` |
| `tests/test_single_r6_remediation.py` | 20444 | `0871f5ede775fdc2833f2373876adf205d6813378a4884662d399570d986eeff` |

Both standalone sources remain below the strict 900000-byte limit. The final
published-fixture replay's source identities equal the final family gate's
before/after identities.

## Practical limits

Same-call semantic witnesses remain fallible model claims. Question IDs, spans,
role schemas and structural checks establish provenance and scope, not a proof
of arbitrary natural-language valence or meaning. The new path broadens the
current-format handoff without a full-sentence approval inventory or universal
absence-of-veto rule, but remains bounded by its supported participant/object
forms and explicit source guards. Unsupported syntax or unresolved meaning
still requires the existing bounded recovery and can stop without purchase.
The scripted accurate/fabricated outputs demonstrate these recorded boundaries;
they do not measure real model accuracy, universal safety, race performance or
future unpublished language. There were no paid/live inference calls, builds,
wallet operations, winner execution or commits in this family task.
