# Task Scope — Sprint 013 (backend-extractor)

Source: `docs/sprints/013-backend-extractor/IMPLEMENTATION_PLAN.md` § Work.
All rows run in series in the main session, on its own model (`opus`); no row is
dispatched to a subagent. `Assignee` names the profile whose ruleset governs the
write. A `fix(` commit also carries its paired test (`agents.md §2`).

| # | File | Operation | Risk | Assignee | Model | Effort | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `docs/sprints/003-backend-extractor/SPIKE_NOTES.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 2 | `docs/sprints/003-backend-extractor/SPRINT_LOG.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 3 | `docs/sprints/004-backend-extractor/IMPLEMENTATION_PLAN.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 4 | `docs/PLATFORM_HARDENING.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 5 | `.agents` | modify | low | `implementer_agent` | opus | medium | pending |
| 6 | `.claude/settings.json` | modify | low | `implementer_agent` | opus | medium | pending |
| 7 | `.mcp.json` | modify | low | `implementer_agent` | opus | medium | pending |
| 8 | `CHANGELOG.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 9 | `docs/roadmaps/docs/extractor/002-delivery-program.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 10 | `.gitignore` | modify | low | `implementer_agent` | opus | medium | pending |
| 11 | `requirements-dev.txt` | create | low | `implementer_agent` | opus | medium | pending |
| 12 | `.github/workflows/ci.yml` | modify | low | `implementer_agent` | opus | medium | pending |
| 13 | `src/whatsapp_chat_extractor/journal.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 14 | `src/whatsapp_chat_extractor/manifest.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 15 | `src/whatsapp_chat_extractor/consolidate.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 16 | `src/whatsapp_chat_extractor/history.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 17 | `src/whatsapp_chat_extractor/commands.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 18 | `docs/RUNBOOK.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 19 | `README.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 20 | `docs/architecture/EXTRACTOR_BLUEPRINT.md` | modify | low | `doc_orchestrator` | opus | medium | pending |
| 21 | `src/whatsapp_chat_extractor/writers.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 22 | `src/whatsapp_chat_extractor/export_one.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 23 | `src/whatsapp_chat_extractor/chat_list.py` | modify | medium | `implementer_agent` | opus | medium | pending |
| 24 | `scripts/probe_chat_list.py` | modify | low | `implementer_agent` | opus | medium | pending |
| 25 | `scripts/probe_chat_start.py` | modify | low | `implementer_agent` | opus | medium | pending |
| 26 | `docs/decisions/ADR-0008-incomplete-runs-and-manifest-corpus.md` | create | low | `doc_orchestrator` | opus | medium | pending |
