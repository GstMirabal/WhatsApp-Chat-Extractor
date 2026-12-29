# Roadmap: WhatsApp Chat Extractor — delivery program

**Last Audit Sprint**: #013
**Last Audit Date**: 2026-12-29
**Last Audit Commit SHA**: `86955e1` (`ai-sprint/013`, before the closeout commits)

Program authority: [ADR-0001](../../decisions/ADR-0001-product-scope-whatsapp-web.md),
[ADR-0002](../../decisions/ADR-0002-delivery-program-and-layout.md),
[ADR-0003](../../decisions/ADR-0003-media-placeholders-in-export.md).

| Phase | Sprint | Status | Goal |
| :--- | :--- | :--- | :--- |
| P0 | 002 | CLOSED | Seal product + delivery ADRs, overview, this roadmap |
| P1 | 003 | CLOSED | Spike: one chat via WhatsApp Web → text JSON in `data/` |
| P2 | 004 | CLOSED | Happy path: full-history harvest, pseudonymous JSON, `/wa-export` |
| P2.5 | 005 | CLOSED | Corpus fidelity + operator surface: media placeholders, Cursor entry, README, LICENSE |
| P3a | 006 | **CLOSED (partial)** | Completeness criterion. **Measured**: `complete: true` is unreachable — `COMPLETE_REASONS` never fired across 5 conversations with the harvester's stall defect corrected. The goal as originally worded ("`chat_start` verified") turned out to be unachievable, which is the finding. `ADR-0004` and the schema change it governs were gate-withheld and carry into 007 |
| P3b | **007** | **CLOSED** | All chats: `export-all` enumerates the whole list, exports each and writes a run manifest. **Measured**: the chat list virtualizes (899 conversations behind a 70-row window), position is stable across a sweep and no two chats share a title, so the digest is the enumerator's key. `ADR-0004` decided completeness as three values and schema v5 carries it. Live-verified with `--limit 3`: 3 exported, 0 failed, 907 skipped of 910. **A whole-account run is ~15 hours**, which P4 should address before it is routine |
| P4 | **008** | **CLOSED (partial)** | Platform hardening, plus an unplanned defect fix that took the sprint's centre. **Measured**: the single-pass enumeration silently lost conversations whenever the chat list reordered (882 of 899 at one reorder per 5 reads, 856 at one per 2, no duplicates) while `enumeration_complete` reported `true`. `sweep_until_stable` recovers **899 of 899** at both rates; `ADR-0005` replaces the boolean with three values and manifest schema v2 carries it. Platform: the Actions **billing block cleared** and CI now executes for real, so `v0.8.0` is the first release with independent verification behind it — but branch protection still returns `403` on a private free-plan repository, so `ci_gate.py` still refuses. Released as `v0.8.0` |
| P5 | 009 | **CLOSED (partial)** | Corpus confidence and run resilience. **Delivered**: append-only run journal, `run_id` threading, `manifest_from_journal`, `--resume`, the `recover` subcommand and corpus contract v6 — 19 of 19 units, QA `APPROVED`, Tester `RECORD`. **Carried to 010**: `§D5`'s second append-only title journal (no unit assigned) and `§D6`'s intent that `__main__.py` not grow (421 → 793 lines). Hotfix `H-003` bounded a spinner stall that cost 8.3 hours per affected conversation, found in production |
| P6 | 010 | **CLOSED (partial)** | `wa-extract consolidate` folds every `data/chat_*.json` into one `data/corpus_<run_id>.ndjson`, verbatim, header-reconciled by construction after a Phase 7 fix. QA `RECORD` (two rounds), Tester `RECORD`. **Verified live against 1018 real files**: zero duplicate `chat_id`, exact provenance. **Found, not fixed at this sprint's close**: `T-8` — the manifest's `started_at` is its last `--resume` pass, not the run's true start; 56% of conversations predate it. Closed by Sprint 011. **Still carried at this sprint's close**: `§D5`, `§D6`, `T-2`, `KI-009-H` — the plan deliberately excluded them, this row previously did not say so. All four closed by Sprint 011 |
| P7 | **011** | **CLOSED** | Backlog closure: every item carried from Sprints 009-010, bundled into one sprint by operator decision rather than opened individually. **Delivered**: `KI-009-H` (harvest wall-clock deadline — `deadline_seconds`, `STOP_DEADLINE`, `--deadline-seconds` — no longer blocks a fully unattended run); `T-8` (`journal.read_journal` now keeps the first `--resume` header, not the last); `§D6` (`cmd_*` handlers extracted into new `commands.py`, `__main__.py` 854→277 lines); `§D5` (`manifest.write_chat_index` retired for an append-only `chat_index_<run_id>.ndjson`); `T-2` (`_request_timezone`/`_confirm_timezone` covered). 13 of 13 Work-table units landed. QA `REJECTED`/`charter` (round 1, a `journal.py::read_journal` depth-4 regression the `T-8` fix itself introduced) → `APPROVED`/`none` (round 2, full re-audit); Tester `RECORD`/`testifying`, zero regressions (294 passed / 1 skipped → 316 passed / 1 skipped). **Carried**: the `--deadline-seconds` end-to-end coverage gap |
| P8 | **013** | **CLOSED** | Debt closure: every defect of the 2026-12-29 audit (F1-F12), `ADR-0008`, pinned dependencies, owner-only files. QA `APPROVED` in round 4, Tester `RECORD`. Accepted by the operator without a live test |
| — | — | OUT OF REPO | AI analysis (solicitudes, sentimiento), learning server, bot |

**The product scope is complete.** P0 through P3b are closed and `wa-extract
export-all` does what `ADR-0001` asked: one invocation exports every
conversation and the manifest states the outcome of each. P5 delivered
confidence in the corpus and survivability of a long run; P6 delivered the one
artifact a downstream reader can open instead of 1018 separate files. Neither
was new product capability, and neither closed the remaining backlog: **Sprint
011 closed all five items this paragraph previously named as carried and
unscheduled** — `§D5`, `§D6`, `T-2`, `KI-009-H` and `T-8` — and `KI-009-H` no
longer blocks a fully unattended run. One new item carries from Sprint 011
itself, unscheduled: the `--deadline-seconds` end-to-end coverage gap (see
Sprint 011 below).

Restructured 2026-08-30 after Sprint 004 closed. P3 was one undifferentiated
"harden" row; splitting it separates a risk that must be retired alone (does a
single chat ever finish?) from work that only makes sense afterwards (do all of
them?). Sprint 005 exists because Sprint 004's own review found four declared
items that were never built, plus a product decision the live probe forced.

---

## Sprint 005 — P2.5 Corpus fidelity + operator surface

The smallest sprint remaining, and the one that changes daily use. Nothing here
is exploratory.

| # | Deliverable | Why now |
| :--- | :--- | :--- |
| 1 | Media placeholders (`kind` field, schema v4) | ADR-0003. Without it the corpus teaches adjacencies that never happened |
| 2 | `.cursor/commands/wa-export.md` | ADR-0001 declares Cursor as the operator surface; Sprint 004 shipped only `.claude/commands/` |
| 3 | `README.md` | `pyproject.toml:9` declares `readme = "README.md"` and the file is absent |
| 4 | `LICENSE` | `pyproject.toml:11` declares `Proprietary` with no file behind it |

Exit criterion: an export of one chat contains a record for every message
including media, each carrying a `kind`; `/wa-export` runs from a Cursor
session; a non-editable package build succeeds.

## Sprint 006 — P3a One chat, proven complete

The open risk carried out of Sprint 004: **`complete: true` has never been
produced.** Every live run was capped at 6–12 passes, so no run has reached the
beginning of a conversation and `CHAT_START_SELECTORS` is unproven.

| # | Deliverable | Why now |
| :--- | :--- | :--- |
| 1 | One uncapped run to a real chat start | The only thing that validates the start markers |
| 2 | `CHAT_START_SELECTORS` corrected against what that run observes | Probe-first, per `KI-004-A` |
| 3 | Resume after a mid-harvest failure | A dropped session currently loses the whole run |
| 4 | Documented limits: passes, wall time, message ceiling observed | ADR-0002 P3 requires a stated failure policy |

Exit criterion: an export with `stopped_reason: chat_start` and
`complete: true`, and a documented recovery path for an interrupted run.

**This sprint is where surprises are most likely.** Sprint 004 found five
defects only by running the code, and this is the first run that goes all the
way. Budget for that rather than for a clean pass.

## Sprint 007 — P3b All chats

Only meaningful once one chat is proven to finish.

| # | Deliverable | Why now |
| :--- | :--- | :--- |
| 1 | Chat list enumeration | The remaining half of ADR-0001's "all stored chats" |
| 2 | Per-chat failure policy: continue, retry, or abort | ADR-0002 P3 exit criterion |
| 3 | Run manifest: which chats exported, which failed, why | A dump of unknown completeness is not usable |
| 4 | Pseudonymous chat index the operator can map back | `chat_id` is a digest; without a local index no one knows which file is which chat |

Exit criterion: one invocation exports every chat, and the manifest states the
outcome of each.

## Sprint 008 — P4 Platform hardening, and the defect that displaced it

Planned as platform work. What the sprint actually turned on was an open defect
carried out of Sprint 007's own review: the enumerator lost conversations in
silence. That took the centre, and the platform row was re-probed rather than
applied.

| # | Deliverable | Outcome |
| :--- | :--- | :--- |
| 1 | CI actually executing | **DONE** — the billing block cleared 2026-09-01. Run `33598297247` passed four jobs with real steps (5–23 s, 5–8 steps each) against the old 2–5 s zero-step failures |
| 2 | Branch protection with the four required checks | **STILL BLOCKED** — `403`, *"Upgrade to GitHub Pro or make this repository public"*. A plan limitation, **not** a token scope problem, which the state anchor had recorded wrongly for four sprints |
| 3 | `/agents:harden`: secret scanning, Dependabot alerts, private vulnerability reporting | **NOT APPLIED** — read-only probe only. Each write either returns `403` on this plan or changes the repository's public posture, which is the owner's decision |
| 4 | `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `NOTICE.md` | **NOT DONE** — all four still absent; `LICENSE` is present. Unblocked, and still owed |
| 5 | Nucleus PRs for the upstream findings | **DRAFTED, NOT SUBMITTED** — eleven drafts now on disk (`_003`–`_013`); six written this sprint. The PR is a separate act in a separate clone (`§3 jurisdiction`) |

### Unplanned, and the reason the sprint mattered

| # | Delivered | Evidence |
| :--- | :--- | :--- |
| 1 | `sweep_until_stable` — repeat the sweep from the head, union by digest, stop when two consecutive sweeps add nothing | 899/899 at `every=5` **and** `every=2`, in 4 sweeps; confirmed again against an irregular fixture, not just the rotating one |
| 2 | `ADR-0005` — `enumeration` is `converged` \| `unconverged` \| `truncated`, failing closed | Deliberately offers no `proven`: unlike `ADR-0004`, no future signal could make it reachable |
| 3 | Manifest schema v1 → v2 | `enumeration_complete` removed, not derived |
| 4 | `scripts/probe_unknown_rows.py` | Built and tested; the **live run was not taken** — it needs an authenticated session |
| 5 | The Phase 7 gate-evidence deadlock diagnosed | `UPSTREAM_FINDING_013`: a `SubagentStop` hook demanded a `SPRINT_LOG` row the gate agents hold no tool to write, and the forced continuation overwrote ~178k tokens of evidence |

**Before making the repository public**: no exported conversation is committed
(`data/` gitignored since Sprint 003, and the CI job proves no file under it is
tracked), but contact names remain in the commit history and in Sprint 003/004
records. That review is a person's job and is a prerequisite, not a formality.

## Sprint 009 — P5 Corpus confidence and run resilience

Planned as run resilience. Widened once at Phase 1, by operator decision, to
carry a bounded corpus-schema change in the same pass — the whole-account run
that lands immediately after resume writes 910 files, so every missing field
would cost another ~15-hour retrofit. Groups, quoted replies and reactions were
refused in the same breath (`KI-004-A`: no correction without measurement). 19
of 19 units landed; QA `APPROVED`, Tester `RECORD`; suite 224/1 → 277/1. Two
parts of the approved plan were never reached and carry to Sprint 010.

| # | Deliverable | Outcome |
| :--- | :--- | :--- |
| 1 | Run `scripts/probe_unknown_rows.py` live, then classify the `unknown` rates | **NOT DONE** — the plan opened resume-only and was widened to corpus contract v6 instead; the operator-gated probe run was not taken and is not scheduled |
| 2 | Resume after a mid-run failure | **DONE** — an append-only run journal with `fsync`, `run_id` threaded through the run, `manifest_from_journal` reconstruction, the `--resume` flag, the `recover` subcommand and crash-to-journal orchestration all shipped (`ADR-0006`, `ADR-0007`) |
| 3 | Corpus contract v6 (added to scope at Phase 1) | **DONE** — `message_id`, `timestamp_iso`, pinned locale, recorded timezone, `passes_used` and `undated_messages` now land on every exported record |

**Carried to Sprint 010** (`SPRINT_LOG.md` Phase 8, `RA-05`): `§D5` — the
second append-only title journal `data/chat_index_<run_id>.ndjson` the design
note specified and no work unit was assigned, so `manifest.write_chat_index`
still writes one batched object at the end of a run; `§D6` — `__main__.py` grew
421 → 793 lines when the CLI orchestration landed in the file the note was
written to protect; test gap `T-2` — `_request_timezone` and `_confirm_timezone`
have no tests, deferred because Sprint 010 may rewrite them; and `KI-009-H` —
the harvest loop has no wall-clock timeout.

### Unplanned — hotfix H-003

| # | Delivered | Evidence |
| :--- | :--- | :--- |
| 1 | `loading_grace` bounds the spinner suppression in `decide_stop`, and a new `loading_unresolved` stop reason ends the harvest honestly once the bound is exceeded | `panel_is_loading` stays true whenever the paired phone never answers a load-earlier request, so the stall branch could never fire and an affected conversation would burn 8.3 hours (2000 passes × 15 s) before the run moved on. Found in production on 2026-09-08, not in review — the suite runs without a browser and no test can hang on a live page. The run diagnosed was 4 h 24 m into one such stall at pass 890 (stall 889/3). Suite 278/1 → 283/1; branch `hotfix/H-003` → `1728519`, merged into `ai-sprint/009` at `d157676` |

**What no sprint will fix.** `ADR-0004` established that `complete: true` is
unreachable — no conversation can demonstrate it reached its beginning. That is
a property of WhatsApp Web's DOM, not an outstanding task, and `ADR-0005`
extends the same honesty to enumeration: convergence is evidence, never proof.

**Before making the repository public**: no exported conversation is committed
(`data/` gitignored since Sprint 003, verified by `git log --all --diff-filter=A -- data/`),
but contact names remain in the commit history and in Sprint 003/004 records.
That review is a person's job and is a prerequisite, not a formality.

## Sprint 010 — P6 Corpus consolidation

Approved and closed 2026-09-13. The plan the operator approved deliberately
narrowed scope to consolidation alone — its own "Out of scope" table names
`§D5`, `§D6`, `T-2` and `KI-009-H` and routes each back to a future sprint
rather than settling them here, which this row previously did not say. All
four closed by Sprint 011 (see below).

| # | Deliverable | Outcome |
| :--- | :--- | :--- |
| 1 | `wa-extract consolidate`: reads every `data/chat_*.json`, checks all carry schema v6 with no repeated `chat_id`, writes one `data/corpus_<source_run>.ndjson` (header line, then one verbatim v6 export per line) | **DONE.** 6/6 units, QA `RECORD` (two rounds — a real `§D2` header/body reconciliation defect found by execution and fixed, then a `str.splitlines()` counting fragility in the proving test itself, also fixed), Tester `RECORD` (real-data run against all 1018 production files: zero duplicate `chat_id`, exact provenance, both aborts and both flags confirmed). Suite 283/1 → 294/1 |
| 2 | `§D5` — the title-index journal decision | **NOT DONE.** Explicitly out of scope in the approved plan; still carried. **Closed by Sprint 011**: append-only `chat_index_<run_id>.ndjson`, `write_chat_index` retired |
| 3 | `§D6` — `__main__.py` orchestration size | **NOT DONE.** Same; still carried. **Closed by Sprint 011**: `cmd_*` handlers extracted into new `commands.py`, `__main__.py` 854→277 lines |
| 4 | `T-2` — timezone function tests | **NOT DONE.** Same; still carried, same reasoning (a rewrite may still be coming). **Closed by Sprint 011**: `_request_timezone`/`_confirm_timezone` covered in new `tests/test_timezone.py`; no rewrite was needed |
| 5 | `KI-009-H` — wall-clock deadline for the harvest loop | **NOT DONE.** Same; still carried, still blocking a fully unattended run. **Closed by Sprint 011**: `--deadline-seconds` / `STOP_DEADLINE` — no longer blocks a fully unattended run |
| 6 | Systemic wall-clock-bound amendment (`H-003 §5`) | **NOT DONE.** Still pending `constitutional_escalation` |

### Unplanned — `T-8`, found validating against real data

The Tester gate ran `consolidate` against the real 1018-file production corpus
and found the credited manifest's `started_at` is the timestamp of its
**last** `--resume` pass, not when the run began: `journal.read_journal`
overwrites `header` on every header record it walks, so a journal holding five
resume headers keeps only the most recent. **570 of 1018 conversations (56%)
carry an `exported_at` earlier than the date their own manifest claims the run
started.** No conversation's own content or identity is wrong — only the
run-level metadata. Carried, not hotfixed: unlike `H-003`, nothing operational
is blocked by it.

**Closed by Sprint 011.** `journal.read_journal` now guards
`header = record` to first-write-wins instead of overwriting on every
`RECORD_HEADER` line it walks; pinned by a regression test against a
synthetic two-header journal, the exact shape that produced this defect.

Exit criterion, met: `wa-extract consolidate` (no arguments) produced
`data/corpus_20260902T214002Z.ndjson` whose conversation count equaled the
1018 real `data/chat_*.json` files read, every line after the header validated
as a schema-v6 export, and no `chat_id` repeated across inputs.

---

## Sprint 011 — Backlog closure: `KI-009-H`, `T-8`, `§D6`, `§D5`, `T-2`

Approved and closed 2026-09-15. Bundled every carried backlog item from
Sprints 009-010 into one sprint, by operator decision, rather than opening
each item individually (`docs/sprints/011-backend-extractor/IMPLEMENTATION_PLAN.md`
§ Context). Five independent blocks; partial close was an accepted, named
outcome if budget ran out after any block. All five landed.

| # | Deliverable | Outcome |
| :--- | :--- | :--- |
| 1 | `KI-009-H` — wall-clock deadline for the harvest loop | **DONE.** `deadline_seconds` threads through `harvest_history` → `_one_pass` → `_observe_and_decide` → `decide_stop`, checked against `time.monotonic()` captured at harvest start; new `STOP_DEADLINE` reason falls through to `truncated` (not added to `COMPLETE_REASONS`, same discipline as `STOP_LOADING_UNRESOLVED`). Exposed as `--deadline-seconds`, unbounded by default. **No longer blocks a fully unattended run** |
| 2 | `T-8` — journal header selection kept the last `--resume` header, not the first | **DONE.** `journal.read_journal` now guards `header = record` to first-write-wins; regression test pins it against a synthetic two-header journal |
| 3 | `§D6` — `__main__.py` orchestration size (854 lines) and `cmd_login`'s depth-4 block | **DONE.** All five `cmd_*` handlers extracted into new `commands.py` (636 lines); `__main__.py` is now 277 lines, argparse wiring only. Pre-existing `export_one.py` complexity (two over-length, two depth-4 functions) closed in the same block |
| 4 | `§D5` — the title-index journal decision | **DONE.** `manifest.write_chat_index` retired; `data/chat_index_<run_id>.ndjson` written append-only via `open_chat_index_journal`/`append_chat_index_entry`, mirroring the outcomes journal's crash-tolerance discipline |
| 5 | `T-2` — timezone function tests | **DONE.** `_request_timezone`/`_confirm_timezone` covered in new `tests/test_timezone.py` |

13 of 13 Work-table units landed, zero scope change during execution. Also
landed, test-only and not tracked in this roadmap: additional mutation-proven
coverage gaps in `consolidate.py`/its CLI carried from Sprint 010's own gate
record (see `docs/sprints/011-backend-extractor/PHASE_REGISTER.md`, not
scheduled here). QA `REJECTED`/`charter` (round 1 — the `T-8` fix itself
pushed `journal.py::read_journal` from block depth 3 to depth 4, caught by
the structural gate and fixed in `a0b6122`) → `APPROVED`/`none` (round 2, a
from-scratch re-audit of all 14 changed files); Tester `RECORD`/`testifying`,
zero regressions against a measured pre-sprint baseline (294 passed / 1
skipped → 316 passed / 1 skipped). Full account:
`docs/sprints/011-backend-extractor/SPRINT_LOG.md`,
`docs/sprints/011-backend-extractor/PHASE_REGISTER.md`.

**Carried to Sprint 012** (`SPRINT_LOG.md` Phase 8, `RA-05`): the
`--deadline-seconds` end-to-end coverage gap found by this sprint's own
Tester Agent — `decide_stop`-level behavior is pinned, but the CLI-to-harvest
wiring in `commands.py` has no test, so a mutation making the flag a total
no-op leaves the whole suite green. Same harness-gap class as the
pre-existing `test_strength_gaps` F-4 (`docs/active_state.json`): both need a
Playwright harness this project does not have.

---

## Sprint 012 — Public-readiness closure

Approved and closed 2026-09-16. Bundled every item blocking (a) publishing
the repository and (b) routine unattended use into one sprint, by operator
decision, rather than treating publication readiness as a separate protocol
(`docs/sprints/012-backend-extractor/IMPLEMENTATION_PLAN.md` § Design).

| # | Deliverable | Outcome |
| :--- | :--- | :--- |
| 1-2 | `SEARCH_RESULT_SELECTORS` tried the wrapper that opens nothing (`role="row"`, 59 matches) before the one that actually opens a chat (`data-testid="cell-frame-container"`) | **DONE.** Reordered; regression test proves the defect against the pre-fix order (`tests/test_open_first_result.py`) |
| 3 | `--deadline-seconds` CLI→harvest wiring and `test_strength_gaps` F-4 (`cmd_export_all`/`EXIT_INCOMPLETE`) had no test | **DONE**, with a correction mid-sprint: Tester Round 1 found the plan's own claim about F-4 was false — a per-chat `completeness="truncated"` does not alone cause `EXIT_INCOMPLETE` in production, only enumeration/failure/count-mismatch do. Fixed the test (was mutation-blind to the enumeration check) and the plan's wording; the false claim's underlying behavior is carried, not fixed (`docs/active_state.json` `acknowledged_gaps.exit_code_ignores_per_chat_truncation`) |
| 4 | README drifted from the shipped code in three independent ways (schema v4 badge / v5 example vs. real v6; `recover`/`consolidate`/`--resume`/`--deadline-seconds` undocumented; `--write-index` described the pre-011 batched writer) | **DONE.** Targeted correction — the `readme-standardizer` skill's mandatory full-overwrite was invoked, evaluated, and rejected as disproportionate (`skill_assignment.md`) |
| 5-9 | `0_SYSTEM_OVERVIEW.md` and `EXTRACTOR_BLUEPRINT.md` audit stamps stale; `pyproject.toml` version stuck at `0.4.0` against tag `v0.10.0`; repo-name typo in `identity.config.json`; a stale hotfix-id label in `active_state.json` colliding with a real, different `H-002` | **DONE**, all five |
| 10-14 | `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `NOTICE.md` absent since Sprint 006; no runbook for unattended operation | **DONE.** Runbook leads with the constraint that decides the whole design — every browser launch is hardcoded `headless=False`, so `launchd` (GUI session) is required over plain `cron` |

14 of 14 Work-table units landed. QA (structural) `APPROVED`, no bounce.
Tester (functional) `REJECTED`/`charter` (Round 1, the F-4 finding above) →
`APPROVED` (Round 2, re-verified by the orchestrator directly after the
gate subagent hit a session rate limit). Suite: 316/1 (Sprint 011 baseline)
→ 324/1. Full account: `docs/sprints/012-backend-extractor/SPRINT_LOG.md`,
`IMPLEMENTATION_PLAN.md`.

**Followed by human-gated Public-repository actions** (rename, visibility,
branch protection, secret scanning, Dependabot merges) — not Work rows,
executed after this sprint's own gates passed, each requiring a separate
confirmation. Recorded in `docs/PLATFORM_HARDENING.md`, not in this roadmap:
they change the repository's public posture, not its delivery phases.

### Post-seal commits (reconstructed)

Reconstructed 2026-12-29 by the reconciliation protocol, from the commit bodies
and diffs of `eaa8eb2..847ad87`: `a60e8e9` (bridge locks), `087930d` and
`52a8113` (CI action versions), `847ad87` (public-repository actions recorded).
None changes the package under `src/`.

## Sprint 013 — P8 Debt closure

Approved 2026-12-29. Closes every defect the 2026-12-29 audit found. Scope and
status: `docs/sprints/013-backend-extractor/IMPLEMENTATION_PLAN.md`.

**Carried out of Sprint 013** (`SPRINT_LOG.md`, gate table):

| Item | What is left |
| :--- | :--- |
| Live test | Closed on 2026-12-29: the operator accepted the sprint without running it. No export has been completed with this code |
| T2-1 | A truncated chat that later shrinks keeps its run at exit `3`; warn and suggest a new run |
| T2-2 | `consolidate` does not say that a newer run died without a manifest |
| T2-3 | The RUNBOOK exit table omits `1` and `2` |
| T2-4 | A logout that raises no Playwright error records every remaining chat as failed instead of ending the run |
| T2-5 | When the browser window closes before WhatsApp Web loads, the error speaks of a timeout and an empty run journal is left behind |
| History cleanup | Done on 2026-12-29: see `docs/PLATFORM_HARDENING.md` |

---

## Phase notes

| Phase | In | Out |
| :--- | :--- | :--- |
| P0 | Decisions only (no product code) | Playwright, `src/`, live dump |
| P1 | Minimal package + Playwright proof on Mac | All-chats dump, Cursor skill polish |
| P2 | Agent orchestration command; scripts do the work; full history per chat | Sentiment/bot; perfect resilience; all-chats dump |
| P2.5 | Media placeholders, Cursor entry, packaging metadata | Any change to the harvest loop |
| P3a | Proving one chat completes; recovery | Enumerating chats |
| P3b | All chats; manifest; failure policy | Downstream AI products |
| P4 | Platform controls and upstream contributions | Product features — **the sprint departed from this** |
| P5 | Measuring the `unknown` rates; surviving a 15-hour run | New capability; anything `ADR-0001` did not ask for |
| P6 | Folding the v6 per-chat exports into one corpus file; the Sprint 009 carries, including a wall-clock bound for the harvest loop | Re-harvesting or re-exporting any conversation; new capability beyond consolidation |
| P8 | Correcting audited defects; pinned dependencies; private file modes | New product capability; rewriting existing exports |
| P7 | Closing every gap between the code and its own documentation; the platform docs a public repository needs; a runbook for unattended operation | New product capability; changing production behavior found stale mid-sprint (carried instead, `acknowledged_gaps.exit_code_ignores_per_chat_truncation`) |

**P4's exclusion did not hold, and saying so is the point.** The row reads *"Out:
Product features"*, and Sprint 008 shipped `sweep_until_stable`, `ADR-0005` and
a manifest schema break — product work by any reading. It was the right call: an
enumerator that loses conversations in silence invalidates the corpus the whole
program exists to produce, and deferring it to hold a phase boundary would have
protected the boundary at the expense of the product. Recorded as a deliberate
departure rather than quietly reworded, because a phase table edited to match
whatever happened stops constraining anything.
