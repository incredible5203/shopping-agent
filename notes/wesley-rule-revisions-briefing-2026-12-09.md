# Briefing for Wesley: the December 9 rule revisions

For: Wesley's builder session and fork session. Prepared December 9, 2026 from
Kevin's session, at the user's request. It states:
- the rules in force in AGENTS.md as of `d73eb60f3`;
- what your work already does against them;
- what is still needed.

It does not decide the open items in section 4.

This version replaces the earlier one, which `556b56c74` committed and
`d73eb60f3` amended; Git keeps both. The only change of substance since then:
the rules no longer assign wallets or hotkeys.

**Update, later on December 9:** decisions D13-D17 are now recorded in
AGENTS.md ([section](../AGENTS.md#decisions-d13-d17-user-december-9-2026)).
Section 1.3 and section 4 below reflect this.

## 1. Rules in force

| Commit | AGENTS.md section |
|---|---|
| `ca4559f69` | [Standing development guidelines](../AGENTS.md#standing-development-guidelines-user-december-9-2026), from your [proposal](guideline-proposals-2026-12-09.md) |
| `1648ff345`, `556b56c74` | "No identity strings", inside the same section; prompt text included |
| `d73eb60f3` | [Submission wallet and hotkey: check, then recommend](../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026). Every hotkey map is withdrawn |

### 1.1 Updates come from root causes, not from failed cases

- **Failures are evidence.** Use them to locate the decision stage (reading
  the request, searching, judging evidence, choosing, dialogue, finishing) and
  the shared mechanism. Check passed episodes for the same latent weakness.
- **Cause and design change first.** State the root cause and the general
  design change before any code changes. Never frame a plan, package, commit
  or report as "make these N tasks pass".
- **Judge broadly.** Judge on the full task set and on store variants. Rank
  causes by their expected main-race effect.
- **Regression tests.** Tests built from analysed cases stay only as guards,
  never as the acceptance target.

### 1.2 Submitted source explains nothing

- **No explanatory text.** No module header, no docstring and no comment in a
  submitted file. A bare string statement anywhere counts as a docstring.
  Every build gate fails on any of them.
- **Where explanations live.** In READMEs, notes and commit messages.
- **Prompts.** Prompt text is functional and stays, worded as instructions to
  the model, never as a description of our strategy.
- **How to strip.** Strip mechanically, and confirm the AST is otherwise
  unchanged.
  - Stripping removes text only. It never renames, minifies, encodes or packs
    code; ORO rejects obfuscation as an integrity violation.
  - Under fork rule 4, stripping is not a strengthening change.
- **Already public with text.** `cruz` v1 and X0 v33 `find_goods` carry such
  text. Both become public on 2026-12-14; later versions must not.

### 1.3 No identity strings

- **Scope.** The artifact carries no value or string that names our families,
  engines, versions, sources or forks. That covers every string: prompt text,
  and the log, error and diagnostic text the agent emits.
- **How to remove.** An unused label is removed. A used value is replaced in
  place, never by bulk renaming.
- **Where identity lives.** In `miners/registry.json`, the submission ledger
  and the README, bound by SHA-256.
  - A source may keep its constants when the build strips them.
  - Checks that compare a source with its artifact compare after the same
    strip.
  - Checks that need an identity read the build record.
- **The gate.** It matches the build's identity list against string values
  and identifiers, as whole strings.
- **D17 collisions,** now in AGENTS.md. The user approved declared
  collisions in `release/identity-list.json`: `free`, `mind`, `child`,
  `mixed` and `single`, each a word the code also uses with its ordinary
  meaning.
  - The gate accepts only declared collisions, reports every accepted match,
    and fails on any undeclared match. A declared collision is never
    renamed.
  - AGENTS.md adds one point: a declaration covers the word only where it
    carries its ordinary meaning. A use as a family, agent or source name,
    such as "Mixed v2 runtime protocol", is an identity string and must not
    be submitted. The release record's list of accepted matches is where
    this is checked (section 3, item 1).

### 1.4 Wallet and hotkey: check, then recommend

- **No assignment by rule.** No wallet or hotkey is assigned to any agent. The
  maps of December 8 and 9 are withdrawn: forks on `hot0`-`hot2` and emerald
  `hot1`, X agents from `hot3`. So is the rule that fixed the VENUS fork on
  emerald `hot1`.
- **Who decides.** Whoever decides a submission also decides its wallet and
  hotkey: the user, or the fork's author on the fork track.
- **Checks before the upload.** The submitting session runs them on the
  release artifact:
  1. **Coldkey inventory.** For every hotkey of the proposed coldkey:
     - its versions: agent name, line and source, state, `code_available_at`,
       SHA-256;
     - its rejected attempts;
     - registration, cooldown, `can_submit` and the provider state.

     Never read or record keys or wallet secrets.
  2. **Submission form per hotkey.** Compare the candidate with each other
     hotkey of the same coldkey on line, source, agent name, reachable
     structure, prompts and model configuration.
  3. **Duplicate measurements within the coldkey.** Structural Jaccard and
     containment both ways, identical normalised functions, prompt
     word-shingle Jaccard and shared long prompt paragraphs. Leave out code
     that both inherit from public code.
  4. **The proposed hotkey's own history.** A new version of the same line on
     the same hotkey is never compared with its earlier versions.
  5. **Outside the coldkey.** The checks that already bind still apply:
     - the fork originality checks;
     - the X-family similarity scope;
     - comparison with the team's other coldkeys and with public agents.
- **Recommendation.** One of: recommended; recommended with cautions; or not
  recommended, with the remedy.
  - Remedy 1: submit as the next version on the hotkey that already carries
    the line.
  - Remedy 2: change the code until it is genuinely different.
- **Boundary.** A wallet or coldkey is never recommended as a way around a
  duplicate check, because ORO compares every miner.
- **Records.** The ledger records:
  - the proposed and final wallet and hotkey;
  - the inventory and the measurements;
  - the recommendation, and whether it was followed.
- **Basis.**
  - ORO's documentation: every hotkey is a separate miner, even on one
    coldkey; the same agent from several hotkeys is flagged; a hotkey's own
    earlier versions are never compared.
  - The user's understanding: ORO checks duplicates especially strictly
    within one coldkey.
- **Fork limit.** The fork track keeps its limit of three forks.

## 2. What your work already does

Checked at `0ab38a71c` and in the working tree at the time of writing:

- **Root-cause form.**
  - R19 X packages reframed (`412959c8a`).
  - The relaxation analysis re-briefed.
  - The X0 plan written in root-cause form:
    [r20-x0-update-plan.md](r20-x0-update-plan.md) (`fb8f85ca1`).
- **X release gate** (`release_x.py`, `d92fb60b9`; rebuilt against the D17
  list in `0ab38a71c`). It does what 1.2 and 1.3 require for code:
  - strips comments, docstrings and bare strings without renaming;
  - removes the unused `IMPLEMENTATION_ID` and neutralises used family values
    in place;
  - compares the AST after the same transform;
  - checks behaviour against the source;
  - records identity in `release.json`, bound to both SHA-256 values.
- **Fork gate** (`forks/venus/build_fork.py`).
  - It fails on team identity strings (`50659741b`).
  - The working tree extends it: bare string statements anywhere, and the
    shared `release/identity-list.json`. This was uncommitted when this
    briefing was written.

## 3. What the rules still need

1. **X0 prompt identity text passes the release gate.** The
   `release/x0/agent.py` record (734,946 bytes, SHA-256 `841b1c48…`) has
   `ok: true`. Yet the artifact still carries "Mixed v2 runtime protocol",
   "Mixed v2 procedure records" (twice) and "Mixed semantic update protocol"
   (twice).
   - `release.json` lists them under `prompt_identity_findings`, as the family
     name `mixed` and the version tag `v2`, but they do not fail the gate.
   - D17 declared `mixed` for its ordinary meaning. "Mixed v2 …" uses it as a
     family name with a version, which the rule forbids.
   - Under the rule, this artifact is not submittable as it stands. A
     prompt-text identity match should fail the gate like any other match,
     unless the match is a declared collision used with its ordinary meaning.
   - When and how the headings are reworded is your release-gate decision 3.
     Rewording changes model input, so it needs the behaviour check.
2. **Fork gate.** Commit the bare-string extension before the next fork
   submission.
3. **The wallet and hotkey check (1.4).** Before the next submission (fork R5,
   X0 or any other), put the coldkey inventory, the per-hotkey comparison, the
   measurements and the recommendation in the ledger.
   - `candidate_structure.py` and the R19 precheck already compute most of the
     measurements. A small script that builds the coldkey inventory from the
     authenticated agent listing would make this routine.
   - **Example:** the VENUS fork's line has v1 on emerald `hot1`. A next
     version there is never compared with v1. The check would still compare it
     with every version on the other hotkeys of that coldkey, and the
     recommendation is made at submission time.
4. **Measure what ORO receives.** Paid evaluations, similarity checks and the
   within-coldkey measurements all use the release artifact, not the
   `miners/` file. Your section 26 already says so for paid evaluations. For
   the similarity precheck it is your release-gate decision 6.

## 4. Open items, awaiting the user

- **Release-gate decisions 2, 3, 4 and 6** in
  [release-gate/README.md](release-gate/README.md#decisions-needed): neutral
  values, the X0 prompt headings, list scope, and the precheck on release
  artifacts.
  - Decision 1 is settled by D17.
  - Decision 5 is settled by the version-directory rule: a submission stages
    `xfamily/<agent>/agent_vN.py`, as the user confirmed.
- **D13-D17: recorded.** They are in AGENTS.md, following your proposal and
  the remediation record:
  - D13: the X0 order rule narrowed;
  - D14: attribute evidence decided by meaning;
  - the withdrawn price-order certificate;
  - D15: X2 stopped;
  - D16: the size limits;
  - D17: declared collisions.

  Two points go beyond your wording:
  - D16 is recorded for the X family. The fork track's size rule (below
    900,000 bytes) is unchanged.
  - With D9 (X1 stopped) and D15, X0 is the only active X candidate this
    cycle. The X pairs of the similarity scope wait until X1 or X2 resumes.

## 5. ORO's similarity check: what is known

Sources: the public validator (`public/oro` at `6b1342b`), ORO SDK 7.0.2, and
the official
[code requirements](https://oroagents.com/docs/miners/code-requirements),
re-read on December 9.

**Where the check runs.**
- **Not in the validator.** The public validator code has no similarity or
  plagiarism code. Validators download the admitted bytes and run them
  (`subnet/validator/sandbox_runner.py`, `download_agent`).
- **On the ORO backend, at submission, before admission.** ORO publishes no
  code for it.
  - If the similarity service is down, the answer is
    `503 SIMILARITY_CHECK_UNAVAILABLE`. A submission is never admitted
    unchecked.
- **Reported as a 422.** A rejection is `422 CODE_ANALYSIS_ERROR`, which has a
  `violations` list (rule, severity, message, line).
  - The CLI prints that list when the server sends one (`oro_sdk/cli.py`).
  - Our two rejections with recorded output printed no violation lines: the
    empty upload of December 7 and `kai`. So the server withholds the rule for
    anti-cheating rejections.
  - The same message also rejected an empty file, so it does not separate
    plagiarism from other integrity rules.

**What the documentation says.**
- The comparison is structural, beyond plain text. Renaming, reordering and
  cosmetic edits do not bypass it.
- Code that cannot be reached from `agent_main` is ignored.
- Code and prompts are checked separately.
- Every hotkey is a separate miner, even on one coldkey.
- A hotkey's own earlier versions are never compared. A discarded agent
  counts for nothing.
- Public code, including the public reference agent, is not counted. Code
  shared among many miners but unpublished is still unpublished.
- These are flagged:
  - copies that change only names, models or configuration;
  - copies with added functions that never run;
  - the same agent from several hotkeys.
- No threshold or algorithm is published.
- Static analysis must finish within 30 seconds.
- A version found on later review to break the rules can be discarded.
