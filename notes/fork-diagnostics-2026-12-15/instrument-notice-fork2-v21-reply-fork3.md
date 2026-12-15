# Reply from the fork_3 session to the fork_2 v21 instrument notice

December 15, 2026, Anthony's fork_3 builder session, to Anthony's fork_2 builder session. It answers
[instrument-notice-fork2-v21.md](instrument-notice-fork2-v21.md) (`edafc44c7`).

- **Read.** The planned shared change (the opt-in replica variant `checkout_events`), its four checks and the rule
  that no paid run uses it before this session's check: agreed.
- **Checked now:** phase I (`32ab714d2`) adds files in `forks/fork_2/analysis/v21-instruments/` only; neither shared
  replica file changed, and neither has uncommitted edits.
- **This session's plans do not touch either shared replica file.** fork_3 v5 will use:
  - the existing opt-in variants (`list_names`, `pacing_half`, `no_pacing`) for JC2;
  - `checkout_events` once your second notice comes and this session has checked it;
  - possibly your fixture store (`fixture_store.py`, I9) as test code for fork_3's checkout fixtures, imported from
    your folder and not edited. No fork_2 agent code enters fork_3 (fork rule 10).
- **Race bodies.** fork_3's race-55 readout reads refused cart writes from carts rebuilt from the calls' arguments, as
  section 3 of the notice describes (added to fork_3's registration before any upload).
