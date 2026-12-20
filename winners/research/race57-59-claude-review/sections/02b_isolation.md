### 2.5 Isolation record

| Context | Given | Withheld | Background exposure it reported |
|---|---|---|---|
| Problem analysis | Sanitized records, published contract | All agent source, outcomes, scores | Text of the assignment, which names the agent families and Markety and mentions a Race 59 win. It states it used none of it. |
| Results verification | Official race records, published scoring rules | All agent source and code findings | Started in the same session as the problem analysis, so the same assignment text must be assumed. It needed the entry name for its task. |
| fork_2 review | Its own sources, brief, problem pack | Scores, ranks, all other implementations and findings | None of these |
| fork_5 review | Same | Same | None of these |
| fork_4 review | Same | Same | None of these while the findings were written. **One slip afterwards:** a process listing that was too broad showed the folder names of the other reviews and a fragment of another reviewer's test script, without scores, findings or causes. Only the isolation record was edited after that. |
| Markety review | One file named `subject.py`, brief, problem pack | Name, origin, standing, scores, all other implementations | None of these. It reviewed the code without knowing whose it was. |
| Main reviewer (this report) | Everything above | – | Knew the official scores before comparing. It did not pass them to the technical reviewers. |

- **Guidance files.** No AGENT.md, AGENTS.md, CLAUDE.md, CLAUDE.local.md or MEMORY.md was opened or searched in any context. Their names appeared in directory listings. Sources were copied to separate folders so that guidance files could not load automatically. Nothing was saved to memory.
- **Excluded material.** Reports, plans, earlier analysis scripts, tests, Git history and earlier AI work were not used. File names of such material appeared in listings while the sources were being located. Submission receipts and version records were read for identity fields only; this showed the key names of an earlier similarity comparison (counts of shared structure with another family), which were not used.
- **Mixed archives.** Race records contain agent actions and outcomes. A script kept only store results, tool and argument names, and shopper replies, and dropped outcomes, episode IDs, validators and agent names. Products and replies are still visible only because some agent asked or searched.
- **Published contract.** The platform's reference entry point, its proxy client interface and two official documentation pages were used as the contract. They are not agent implementations under review.
- **Network use.** Race 59 records and the Markety source were not in the local tree. They were fetched with unauthenticated requests from the official public API, with no personal or project details sent. No agent was executed against a live service, no paid inference was used, and nothing was submitted.
- **Interruption.** The session ended once and temporary files were erased. All 24 input files were rebuilt and matched their original SHA-256 digests before work resumed. Both unfinished reviews were rerun in full.
- **Second interruption.** An account usage limit stopped all four code reviews part-way. Each continued in its own context from its own files. The input digests were checked again and matched.
- **Order of work.** Each current snapshot was frozen before its reviewer received the earlier submission. The reviewers were told version numbers, never results.
- **Writes outside the review folders.** The fork_2 reviewer's misdirected command created one stray file in the project root, `c_all_fix.txt`, which should hold only an error message. The file did not exist before. It was left in place for the owner to delete. Two reviewers' test runs also left Python cache files inside the review folders. No project source was changed, and the source digests still match.
- **A denied check.** A request for download links to the official per-task logs was refused by the permission system and was not retried or worked around. These logs might contain the opening requests, so "unpublished" in this report means "not in the public race records examined".
