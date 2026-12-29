# Sprint Log: #013

**Stack / Layer**: `backend` / `extractor`
**Branch**: `ai-sprint/013` · **Base**: `main` at `847ad87`
**Plan**: [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) — `APPROVED` 2026-12-29, attended, chat

## Session Metadata

| Field | Value |
| :--- | :--- |
| Session tool | `claude-code` |
| Delegation mode | `native`; execution in the main session, gates in subagents |
| Strategic goal | Close every defect and debt item found by the 2026-12-29 audit |
| Plan commit | `e85d0b9` |

## Sprint Progression

| Block | Units (`task_scope.md` rows) | Subject | Status |
| :--- | :--- | :--- | :--- |
| 0 | 1-4 | Privacy | ✅ done |
| A | 5-12 | Reconciliation, configuration, pinned dependencies | ✅ done |
| B | 13-17, 21-25 | F1 to F12 | ✅ done |
| C | 18-20, 26 | Documentation | ✅ done |
| Phase 8 (Sprint Closeout) | — | `host_term_scan`: not run: no outbox. `NOTICE.md`: nothing vendored, no change needed | ✅ done, with one exception accepted by the human: `PHASE_REGISTER.md` |

## Double-Gate

| Gate | Round | Verdict | Class | Severity | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| QA (structural) | 1 | REJECTED | charter | S1 | Q1 (S1): renaming a namesake and resuming lost a conversation with exit `0`. Q2 (S1): namesakes sharing a window were missed. Q3 (S2): a shorter truncated retry replaced a longer export. Q4 (S2): 0 messages with a start marker is still `proven`. Q5 (S2): `login` created `data/` as `0755`. Q6 (S2): an invalid last journal line ending in a newline is not mended. Q7-Q9 (S3): missing manifest traceback, silent incomplete corpus, page HTML in a traceback |
| QA (structural) | 2 | REJECTED | charter | S1 | Range `f3fc38b..b7bf258`. Q1-Q7 and Q9 fixed as reported, Q8 in part. R1 (S1, `escape`: round 1 only tried a resume after a rename): namesakes that drift apart between passes are taken as renamed, so a resume loses one with exit `0`. R2 (S2): `consolidate` is silent about conversations a crashed run never recorded. R3 (S3): `session.py` still logs Playwright messages. R4 (S3): a shorter `unproven` retry replaces a longer truncated export. R5 (S3): `"counts": null` raises |
| QA (structural) | 3 | REJECTED | charter | S1 | Range `b7bf258..8a8a6ec`. R1-R5 fixed as reported. T1 (S1, `escape`: earlier rounds ran `recover` after a single crash only): `remediation-regression` of `1a0e212`; after two crashes, a chat that left the list or was retitled fills the count of one never reached, so `recover` exits `0` and `consolidate` is silent. T2 (S3): `tests/test_namesake_sequences.py` claims more than it checks |
| QA (structural) | 4 | APPROVED | — | none | Range `8a8a6ec..4247ba0`. T1 and T2 fixed: 5,000 independent histories, 0 deviations. Not run here: the graph battery (no local graph; exit `0` on exported copies in rounds 1 and 2, pin unchanged since) and anything against real WhatsApp Web |
| Tester (functional) | 1 | RECORD | testifying | S3 | Commit `789b5ef`: 379 passed, 1 skipped, in normal, reversed and random order; base 324 passed, 1 skipped. T2-1 (accepted in `ADR-0008` D2, but nothing tells the operator): a truncated chat that shrinks keeps the run at `3`. T2-2: `consolidate` does not say that a newer run died without a manifest. T2-3 (also at base): the RUNBOOK omits exits `1` and `2`. T2-4 (also at base): a logout without a Playwright error records every remaining chat as failed instead of ending the run. The tester was denied reading this log, `ADR-0008` and the severity rules, and judged against the plan, the RUNBOOK and the code |

### Remediation of round 1

| Finding | Commit | State |
| :--- | :--- | :--- |
| Q1 | `809ea41` | fixed |
| Q2 | `e56eb4f` | fixed |
| Q3 | `ee14bba` | fixed |
| Q4 | `f614cdc` | fixed after the A-1 decision below |
| Q5 | `9fe49f6` | fixed |
| Q6 | `556de25` | fixed after the A-1 decision below |
| Q7, Q8 | `4df1651` | fixed |
| Q9 | `ba0d2b4` | fixed |
| R1 | `54da11b` | fixed. Convergence rule 3: `tests/test_namesake_sequences.py` checks every sequence of up to three passes; the rule of `9a05aac` failed 968 checks |
| R2, R5 | `ab66d2f` | fixed |
| R3 | `9b6c154` | fixed |
| R4 | `74274f0` | fixed |
| T1 | `f40f43c` | fixed. Convergence rule 3: the sequence test now covers a list that loses or retitles a chat, with and without `--limit` |
| T2 | `f40f43c` | fixed: the docstring states what is left out |

**A-1 stop and decision.** Q4 corrects `d7a2b7e` and Q6 corrects `ffc04b5`, which
open the second and third remediation chains. Execution stopped before either was
patched, both fixes were proposed to the human, and the human approved them in
chat on 2026-12-29. `check_remediation_chain.py` exits `2` from then on, by design.

**Second decision.** After round 2 the fixes of R1-R5, `--renamed` included, were
proposed to the human, who approved them in chat on 2026-12-29. R2 opens the
fourth remediation chain.

**Third decision.** After round 3 the fixes of T1 and T2 were proposed to the
human, who approved them in chat on 2026-12-29. Before round 4 the remediator ran
15,000 random histories with crashes, limits, failures, namesakes and list
changes: no exit `0` hid a conversation. The same histories on `92806ea` (5,000)
gave 98 wrong exits.

**Live test deferred.** On 2026-12-29 the human decided in chat not to test
against real WhatsApp Web for now, because the tool had completed an export
before this sprint. That export ran the earlier code, so nothing changed here has
run against the real page. Open until then: the plan's second abort criterion
(chats with visible messages marked `truncated`), false `duplicate_titles`, group
detection, and Playwright 1.66.1.

**Live test closed without being run.** On 2026-12-29, after the release, the
human decided in chat not to do it and to accept the sprint as valid. The points
listed above as open are accepted as unmeasured, not as passed.

### Abort criteria

The criteria of the plan were bullets; the close numbered them because
`check_plan_closure.py` reads numbered items. Their text did not change.

| Criterion | Command | Exit | Observation |
| :--- | :--- | :--- | :--- |
| 1 | `pytest tests/test_export_all.py -k browser` | 0 | Not met: a Playwright error is told apart from a lost session. A logout that raises no Playwright error is not (T2-4, also at base) |
| 2 | `pytest tests/test_no_messages.py` | 0 | **Not settled**: simulated pages only. The live test that decides it was not run; accepted by the human |
| 3 | `pytest tests/test_journal.py -k intact` | 0 | Not met: an intact journal keeps every byte, and the tester read files written by the base code with no migration |

### Plan results

| Section | Row | Check | Result |
| :--- | :--- | :--- | :--- |
| Tests | 1 | F1 timeout: `test_a_browser_timeout_on_one_chat_does_not_end_the_run` | passed |
| Tests | 2 | F1 session lost: `test_a_browser_error_with_the_session_gone_ends_the_run` | passed |
| Tests | 3 | F1 reason text: `test_a_browser_error_is_reported_without_its_message` | passed |
| Tests | 4 | F2 torn journal: `test_a_torn_journal_can_be_resumed_and_read_back` | passed |
| Tests | 5 | F3 no message rows: `test_a_page_with_no_message_rows_is_truncated_and_exits_incomplete` | passed |
| Tests | 6 | F4 truncated chat: `test_a_truncated_chat_alone_makes_the_run_incomplete` | passed |
| Tests | 7 | F5 limit: `test_a_limit_does_not_record_an_exported_chat_as_skipped` | passed |
| Tests | 8 | F6 second header: `test_a_resume_replaces_the_enumeration_but_not_the_start` | passed |
| Tests | 9 | F7 two runs: `test_two_runs_of_one_chat_consolidate_the_newest_run` | passed |
| Tests | 10 | F4 failed retry: `test_a_failed_retry_keeps_the_truncated_export` | passed |
| Tests | 11 | F8 group sender: `test_a_group_participant_is_never_recorded_as_me` | passed |
| Tests | 12 | F9 shared title: `test_two_conversations_with_one_title_are_reported` | passed |
| Tests | 13 | F10 modes: `test_every_file_and_the_new_directory_are_owner_only` | passed |
| Tests | 14 | F11 moved chat: `test_a_conversation_that_moved_out_of_the_hinted_window_is_found` | passed |
| Verification | 1 | `pytest -q`, run in parallel parts with the pinned dependencies | 379 passed, 1 skipped (Chromium cannot start in the sandbox) |
| Verification | 2 | `ruff check .` | exit 0 |
| Verification | 3 | `detect_drift.py` | exit 0 |
| Verification | 4 | contact-name `git grep` | exit 1, no results |
| Verification | 5 | `git check-ignore --no-index` | exit 1, no results |
| Verification | 6 | Live `export-all --limit 3`, `--resume`, `consolidate` | NOT RUN: accepted without it by the human on 2026-12-29 |

### Remediation notes

| Gate | Round | Command | Exit |
| :--- | :--- | :--- | :--- |
| QA (structural) | 1 | `check_fix_reproduces.py --range 847ad87..HEAD` | 0 |
| QA (structural) | 1 | `check_remediation_chain.py --range 847ad87..HEAD` | 2 |
| QA (structural) | 1 | `quality_audit.py src` | 0 |
| QA (structural) | 1 | `quality_audit.py scripts` | 0 |
| QA (structural) | 2 | `check_fix_reproduces.py --range 847ad87..HEAD` | 0 |
| QA (structural) | 2 | `check_remediation_chain.py --range 847ad87..HEAD` | 2 |
| QA (structural) | 2 | `quality_audit.py src` | 0 |
| QA (structural) | 2 | `quality_audit.py scripts` | 0 |
| QA (structural) | 3 | `check_fix_reproduces.py --range 92806ea..HEAD` | 0 |
| QA (structural) | 3 | `check_remediation_chain.py --range 847ad87..HEAD` | 2 |
| QA (structural) | 3 | `quality_audit.py src` | 0 |
| QA (structural) | 3 | `quality_audit.py scripts` | 0 |
