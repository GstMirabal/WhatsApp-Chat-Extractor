# Task Scope — Sprint 013 (backend-extractor)

Source: `docs/sprints/013-backend-extractor/IMPLEMENTATION_PLAN.md` § Work.
All rows run in series in the main session, on its own model (`opus`); no row is
dispatched to a subagent. `Assignee` names the profile whose ruleset governs the
write. A `fix(` commit also carries its paired test (`agents.md §2`).

| # | File | Operation | Risk | Assignee | Model | Effort | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `docs/sprints/003-backend-extractor/SPIKE_NOTES.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `a7ed7f8` |
| 2 | `docs/sprints/003-backend-extractor/SPRINT_LOG.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `0fee938` |
| 3 | `docs/sprints/004-backend-extractor/IMPLEMENTATION_PLAN.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `6885e92` |
| 4 | `docs/PLATFORM_HARDENING.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `0f50880` |
| 5 | `.agents` | modify | low | `implementer_agent` | opus | medium | ✅ `6596088` |
| 6 | `.claude/settings.json` | modify | low | `implementer_agent` | opus | medium | ✅ `d7fc1f5` |
| 7 | `.mcp.json` | modify | low | `implementer_agent` | opus | medium | ✅ `a06ae85` |
| 8 | `CHANGELOG.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `83d4388` |
| 9 | `docs/roadmaps/docs/extractor/002-delivery-program.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `9329d56` |
| 10 | `.gitignore` | modify | low | `implementer_agent` | opus | medium | ✅ `ecced68` |
| 11 | `requirements-dev.txt` | create | low | `implementer_agent` | opus | medium | ✅ `7a49da0` |
| 12 | `.github/workflows/ci.yml` | modify | low | `implementer_agent` | opus | medium | ✅ `f412e6b` |
| 13 | `src/whatsapp_chat_extractor/journal.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `f40f43c` |
| 14 | `src/whatsapp_chat_extractor/manifest.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `f40f43c` |
| 15 | `src/whatsapp_chat_extractor/consolidate.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `ab66d2f` |
| 16 | `src/whatsapp_chat_extractor/history.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `f614cdc` |
| 17 | `src/whatsapp_chat_extractor/commands.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `f40f43c` |
| 18 | `docs/RUNBOOK.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `a66d426` |
| 19 | `README.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `cc41d0c` |
| 20 | `docs/architecture/EXTRACTOR_BLUEPRINT.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `2961671` |
| 21 | `src/whatsapp_chat_extractor/writers.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `1a47963` |
| 22 | `src/whatsapp_chat_extractor/export_one.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `cac0de5` |
| 23 | `src/whatsapp_chat_extractor/chat_list.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `809ea41` |
| 24 | `scripts/probe_chat_list.py` | modify | low | `implementer_agent` | opus | medium | ✅ `01e1c3e` |
| 25 | `scripts/probe_chat_start.py` | modify | low | `implementer_agent` | opus | medium | ✅ `446d6e0` |
| 26 | `docs/decisions/ADR-0008-incomplete-runs-and-manifest-corpus.md` | create | low | `doc_orchestrator` | opus | medium | ✅ `14ed1c8` |
| 27 | `src/whatsapp_chat_extractor/session.py` | modify | low | `implementer_agent` | opus | medium | ✅ `9b6c154` |
| 28 | `src/whatsapp_chat_extractor/__main__.py` | modify | low | `implementer_agent` | opus | medium | ✅ `54da11b` |
