# Task Scope — Sprint 013 (backend-extractor)

Source: `docs/sprints/013-backend-extractor/IMPLEMENTATION_PLAN.md` § Work.
All rows run in series in the main session, on its own model (`opus`); no row is
dispatched to a subagent. `Assignee` names the profile whose ruleset governs the
write. A `fix(` commit also carries its paired test (`agents.md §2`).

| # | File | Operation | Risk | Assignee | Model | Effort | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `docs/sprints/003-backend-extractor/SPIKE_NOTES.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `402416e` |
| 2 | `docs/sprints/003-backend-extractor/SPRINT_LOG.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `c32bdfa` |
| 3 | `docs/sprints/004-backend-extractor/IMPLEMENTATION_PLAN.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `cc1b0f6` |
| 4 | `docs/PLATFORM_HARDENING.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `feb1c90` |
| 5 | `.agents` | modify | low | `implementer_agent` | opus | medium | ✅ `6596088` |
| 6 | `.claude/settings.json` | modify | low | `implementer_agent` | opus | medium | ✅ `96cb64c` |
| 7 | `.mcp.json` | modify | low | `implementer_agent` | opus | medium | ✅ `c43f682` |
| 8 | `CHANGELOG.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `93e32b7` |
| 9 | `docs/roadmaps/docs/extractor/002-delivery-program.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `694bd93` |
| 10 | `.gitignore` | modify | low | `implementer_agent` | opus | medium | ✅ `b485d45` |
| 11 | `requirements-dev.txt` | create | low | `implementer_agent` | opus | medium | ✅ `100c09e` |
| 12 | `.github/workflows/ci.yml` | modify | low | `implementer_agent` | opus | medium | ✅ `4d4a7bf` |
| 13 | `src/whatsapp_chat_extractor/journal.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `61f71db` |
| 14 | `src/whatsapp_chat_extractor/manifest.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `61f71db` |
| 15 | `src/whatsapp_chat_extractor/consolidate.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `55f72a4` |
| 16 | `src/whatsapp_chat_extractor/history.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `84082bb` |
| 17 | `src/whatsapp_chat_extractor/commands.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `61f71db` |
| 18 | `docs/RUNBOOK.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `2c022b6` |
| 19 | `README.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `abc3b1f` |
| 20 | `docs/architecture/EXTRACTOR_BLUEPRINT.md` | modify | low | `doc_orchestrator` | opus | medium | ✅ `fb1c9f9` |
| 21 | `src/whatsapp_chat_extractor/writers.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `731c9e0` |
| 22 | `src/whatsapp_chat_extractor/export_one.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `eaee800` |
| 23 | `src/whatsapp_chat_extractor/chat_list.py` | modify | medium | `implementer_agent` | opus | medium | ✅ `b98918b` |
| 24 | `scripts/probe_chat_list.py` | modify | low | `implementer_agent` | opus | medium | ✅ `eecf8f6` |
| 25 | `scripts/probe_chat_start.py` | modify | low | `implementer_agent` | opus | medium | ✅ `31cd7fb` |
| 26 | `docs/decisions/ADR-0008-incomplete-runs-and-manifest-corpus.md` | create | low | `doc_orchestrator` | opus | medium | ✅ `beb3fa9` |
| 27 | `src/whatsapp_chat_extractor/session.py` | modify | low | `implementer_agent` | opus | medium | ✅ `97ec822` |
| 28 | `src/whatsapp_chat_extractor/__main__.py` | modify | low | `implementer_agent` | opus | medium | ✅ `eb24f1d` |
