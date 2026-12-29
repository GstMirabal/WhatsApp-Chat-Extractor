# ADR-0008: What makes a run incomplete, and which files form a corpus
**Status**: `Accepted`
**Date**: 2026-12-29
**Extends**: [ADR-0004](ADR-0004-completeness-criterion.md), [ADR-0005](ADR-0005-enumeration-completeness.md), [ADR-0006](ADR-0006-run-journal-and-resume.md)
**Amends**: [ADR-0006](ADR-0006-run-journal-and-resume.md) — a `truncated` conversation is retried by `--resume`; Sprint 010 `§D5` — the duplicate abort applies only when no manifest is found

---

## 1. Context

The 2026-12-29 audit reproduced four cases in which the tool reported success
over a corpus with a hole in it, and one in which it could not build a corpus.

| Case | Before |
| :--- | :--- |
| No message row matched any selector | 0 messages, `unproven`, exit `0` |
| A conversation was cut short inside `export-all` | exit `0`, never retried |
| Two conversations shared a title | One of them was not exported; nothing said so |
| A group member's message carried no bubble tail | `sender: me` |
| A conversation had been exported by two runs | `consolidate` exited `2` |

## 2. Decision

| # | Decision | Consequence accepted |
| :--- | :--- | :--- |
| D1 | A harvest that seems to reach the top having read no message stops as `no_messages`, which is `truncated`. Any other stop is `truncated` already and keeps its reason | A conversation that really is empty makes its run exit `3` and is retried on every resume |
| D2 | `export-all` exits `3` when any conversation is `truncated`, and `--resume` retries it | An export is replaced only by another export that holds no fewer messages, and never by a `truncated` one when it was not. A chat whose retries always read less than its first, cut export (messages were deleted since) keeps the run at `3` |
| D3 | The journal header records the `chat_id` of each shared title and the manifest their number, `duplicate_titles`, which makes the run exit `3` | It is a lower bound. Two namesakes that never share a rendered window are not seen. The remedy is renaming a contact and resuming with `--renamed`: both conversations are then exported again. The flag is the operator's word: given without a rename, it can hide a namesake |
| D4 | `consolidate` reads the files one run manifest names: `--from-manifest`, or the newest | After a `--limit 3` run the default corpus holds 3 conversations. Files from `export-one` are in no manifest |
| D5 | In a group, a speaker label is never compared with the title. The bubble tail or the sent check decides, else `unknown` | More `unknown` in groups. Files already written keep the wrong `me` until re-exported |
| D6 | The journal header lists the `chat_id` of every conversation its pass found, and `recover` names the ones never reached | A journal from before Sprint 013 has only their number, so an outcome for a chat that left the list can still hide one. A failed or truncated chat that later leaves the list keeps the run at `3` |

`duplicate_titles` in the manifest (v2) and `duplicate_chat_ids`, `renamed` and
`enumerated_chat_ids` in the journal (v1) are additive: a file written earlier has no such key, and readers take its
absence as none.

## 3. Alternatives rejected

| Alternative | Why not |
| :--- | :--- |
| Tell an empty conversation from a broken selector | Nothing measured in the DOM separates the two |
| Take a pass that does not see two namesakes together as proof of a rename | They drift apart in the list on their own. Gate round 2 lost a conversation this way with exit `0` |
| Give each namesake its own id | The title is the only identity the chat list offers; an id built from position would change between runs |
| Let `consolidate` keep the newest file per conversation | It would mix runs, and the header's `source_run` would be false |
| Infer a group member from the previous message's tail | Not measured, and `KI-004-A` forbids classifying what has not been |

## 4. Limits

Group detection uses `group-chat-profile-picture`, seen in two of the five
conversations of the Sprint 006 probe. It has not been re-measured since, and a
group whose windows show no picture before its first label is not detected.
