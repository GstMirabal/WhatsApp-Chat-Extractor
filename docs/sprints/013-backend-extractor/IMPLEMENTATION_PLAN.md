# Implementation Plan: Sprint 013 — backend-extractor

**Ruta canónica**: `docs/sprints/013-backend-extractor/IMPLEMENTATION_PLAN.md`
**Rama**: `ai-sprint/013` · **Base**: `main` en `c5ea125`
**Estado**: `APPROVED`

---

## Context

`v0.11.0` está publicada y el Sprint 012 cerrado. La auditoría del 2026-12-29
encontró una fuga de privacidad, drift del ledger y fallos que la suite no cubre
(324 pasan, 1 omitido; `ruff check .` sale con `0`).

1. **Privacidad.** El nombre completo de un contacto está en 4 líneas de 3
   documentos y en los commits `92c2800` y `4c4f1e4`. El operador puso el
   repositorio en privado el 2026-12-29 y así seguirá hasta resolver la deuda.
2. **Drift.** `detect_drift.py` sale con `2`: `fa51c9a`, `bc61109`, `794bffa` y
   `c5ea125` no figuran en `CHANGELOG.md`.
3. **Cambios sin commit** previos a la sesión: `.agents` (v4.30.0 → v4.46.0),
   `.claude/settings.json` y `.mcp.json`.
4. **Fiabilidad y deuda.** Doce puntos (F1 a F12), detallados en § Design. El
   operador pidió cerrar toda la deuda en este sprint, sin un Sprint 014.

## Design

Los fallos F1 a F6 se reprodujeron con datos simulados. En F7 se reprodujo el
código de salida `2` de `consolidate` con dos ficheros del mismo chat.

| Id | Fallo en `c5ea125` | Corrección |
| :--- | :--- | :--- |
| F1 | `_export_one_ref` captura solo `LookupError` y `RuntimeError`; un error de Playwright en un chat termina `export-all` | Capturar `playwright.sync_api.Error`. Si la lista de chats sigue en la página, registrar `failed` y continuar; si no, relanzar, porque la sesión se perdió |
| F2 | Tras un corte a mitad de línea, `--resume` escribe sobre la línea rota y `read_journal` lanza `ValueError` | Al abrir para añadir, recortar la última línea si no es un registro válido, y registrar un aviso. Se aplica también al índice de chats |
| F3 | Si ningún selector de mensajes coincide, el resultado es 0 mensajes, `unproven`, código `0` | Motivo de parada nuevo `no_messages`, que `classify_completeness` ya resuelve como `truncated` |
| F4 | Un chat `truncated` da código `0` y `--resume` no lo reintenta | `_run_exit_code` devuelve `3` si `counts["truncated"]` es mayor que 0; `exported_chat_ids` excluye los `truncated` |
| F5 | `--resume` con `--limit` registra como `skipped` un chat ya exportado | No escribir `skipped` para los chats de `already_exported` |
| F6 | Al reanudar se usan `enumeration`, `sweeps` y `chats_enumerated` de la primera cabecera | Conservar `started_at` de la primera cabecera (`T-8`) y tomar los otros tres campos de la última |
| F7 | `consolidate` aborta si un chat tiene dos ficheros, lo que ocurre con ejecuciones diarias y ocurrirá con los reintentos de F4 | Leer solo los ficheros que nombra el manifiesto de la ejecución elegida. Sin manifiesto se mantiene el aborto por duplicado |
| F8 | En un grupo, `sender_from_speaker_label` devuelve `me` para cualquier participante cuyo nombre no sea el título | Si aparece `group-chat-profile-picture` (medido en `DOM_PROBE_NOTES.md:142-143`), no comparar etiquetas con el título: decide la cola de la burbuja o el doble check, y si no hay ninguno, `unknown` |
| F9 | Dos chats con el mismo título comparten `chat_id` y uno se pierde sin aviso | Contar los títulos repetidos dentro de una misma ventana, guardar `duplicate_titles` en journal y manifiesto, y salir con `3`. No detecta repetidos que nunca coinciden en la misma ventana |
| F10 | Los ficheros de `data/` se crean legibles por otros usuarios, y un corte al escribir deja un JSON a medias | Crear con modo `0600`, directorio nuevo con `0700`, y escribir en un temporal que se renombra |
| F11 | Los 3 intentos de `open_chat_by_digest` miran casi la misma posición | Buscar en la posición esperada, en la cabecera de la lista y una ventana por debajo |
| F12 | 3 funciones de `scripts/` superan 3 niveles de anidamiento | Extraer el bloque interior, sin cambiar el comportamiento |

**F4 y los reintentos fallidos.** Un resultado `exported` no se sustituye nunca
por uno `failed` o `skipped` posterior: si el reintento de un chat truncado
falla, se conserva la exportación anterior.

**Privacidad en F1.** El mensaje de un error de Playwright puede incluir HTML de
la página, y con él un nombre. El journal guarda solo la clase del error.

**Orden F7 → F4.** F4 crea segundos ficheros del mismo chat; sin F7 antes, cada
reintento rompería `consolidate`.

### Decisiones del operador (aprobadas el 2026-12-29)

| Id | Pregunta | Decisión | Consecuencia |
| :--- | :--- | :--- | :--- |
| D1 | ¿Un chat con 0 mensajes cuenta como incompleto? | Sí | Un chat realmente vacío hará que la ejecución devuelva `3` y se reintente en cada `--resume` |
| D2 | ¿`consolidate` usa solo la ejecución elegida? | Sí | Tras una ejecución con `--limit 3`, el corpus tendrá 3 chats salvo que se indique otro manifiesto con `--from-manifest` |
| D3 | ¿Se actualiza Playwright a 1.66.1 en este sprint? | Sí, en un commit propio | El operador debe reinstalar Chromium y hacer una prueba real |

## Work

| # | File | Operation | Depends on |
| :--- | :--- | :--- | :--- |
| 1 | `docs/sprints/003-backend-extractor/SPIKE_NOTES.md` | Sustituir el nombre del contacto de la línea 31 por `<contacto>` | — |
| 2 | `docs/sprints/003-backend-extractor/SPRINT_LOG.md` | Sustituir el nombre del contacto de la línea 9 por `<contacto>` | — |
| 3 | `docs/sprints/004-backend-extractor/IMPLEMENTATION_PLAN.md` | Sustituir el nombre del contacto de las líneas 15 y 27 por `<contacto>` | — |
| 4 | `docs/PLATFORM_HARDENING.md` | Registrar el paso a privado y añadir la limpieza del historial como requisito para volver a publicar | — |
| 5 | `.agents` | Confirmar el pin v4.46.0 | — |
| 6 | `.claude/settings.json` | Confirmar el cambio pendiente, tras leer el diff completo | 5 |
| 7 | `.mcp.json` | Confirmar la retirada de `git-sync-agent` | 5 |
| 8 | `CHANGELOG.md` | Añadir en `[Unreleased]` una entrada por cada commit del drift, con su SHA | — |
| 9 | `docs/roadmaps/docs/extractor/002-delivery-program.md` | Añadir el registro reconstruido de `5d55565..c5ea125` | 8 |
| 10 | `.gitignore` | Eliminar las líneas 54 y 55, que anulan las excepciones de `wa-export.md` | — |
| 11 | `requirements-dev.txt` | Crear con las versiones exactas de Playwright, pytest, ruff y sus dependencias | — |
| 12 | `.github/workflows/ci.yml` | Instalar desde `requirements-dev.txt` en los trabajos `ruff` y `pytest` | 11 |
| 13 | `src/whatsapp_chat_extractor/journal.py` | F2, F6, F9, F10 y la parte de `exported_chat_ids` de F4 | 15 |
| 14 | `src/whatsapp_chat_extractor/manifest.py` | F2 en `open_chat_index_journal`, F9 y F10 | 13 |
| 15 | `src/whatsapp_chat_extractor/consolidate.py` | F7 y F10 | — |
| 16 | `src/whatsapp_chat_extractor/history.py` | F3 y F8 | — |
| 17 | `src/whatsapp_chat_extractor/commands.py` | F1, F5, F7 en `cmd_consolidate`, F9 y la parte de `_run_exit_code` de F4 | 13, 15, 16 |
| 18 | `docs/RUNBOOK.md` | Actualizar la tabla de códigos de salida, la reanudación y la consolidación | 17 |
| 19 | `README.md` | Corregir el ejemplo de `timestamp_iso` y `source_locale`, y documentar F3, F4 y F7 | 17 |
| 20 | `docs/architecture/EXTRACTOR_BLUEPRINT.md` | Actualizar los contratos de journal, reanudación y consolidación | 17 |
| 21 | `src/whatsapp_chat_extractor/writers.py` | F10 | — |
| 22 | `src/whatsapp_chat_extractor/export_one.py` | F8, detección de grupo | — |
| 23 | `src/whatsapp_chat_extractor/chat_list.py` | F9 y F11 | — |
| 24 | `scripts/probe_chat_list.py` | F12 | — |
| 25 | `scripts/probe_chat_start.py` | F12 | — |
| 26 | `docs/decisions/ADR-0008-incomplete-runs-and-manifest-corpus.md` | Registrar D1, D2, F4, F8 y F9 | 17 |
| 27 | `src/whatsapp_chat_extractor/session.py` | Gate 1 Q5: `data/` y el perfil se crean con `0700` también desde `login` | 21 |
| 28 | `src/whatsapp_chat_extractor/__main__.py` | Gate 1 Q9: un error de Playwright sale por su clase, sin su mensaje | 17 |

Cada corrección de código es un commit `fix(` separado con su test. Los ficheros
con varios fallos reciben varios commits, en serie.

## Dependencies

| Dependency | State |
| :--- | :--- |
| Repositorio en privado | Hecho el 2026-12-29; la API devuelve 404 sin sesión |
| Decisiones D1, D2 y D3 | Aprobadas el 2026-12-29 |
| Push, PR y lectura de CI | Los hace el operador: este entorno no tiene credenciales de GitHub |
| Prueba real con WhatsApp Web | La hace el operador, con su sesión |

## Mechanisms

| Mechanism | Type | Invoker |
| :--- | :--- | :--- |
| Ninguno nuevo | — | — |

## Cost

| Field | Value | Reproduce |
| :--- | :--- | :--- |
| Delegation | `native` | `docs/active_state.json`, campo `delegation_mode` |
| Work units | 26 | Filas de § Work |
| Subagents dispatched | 0 | Aún sin ejecución |
| Session ratio | Sin medir | La sesión no se ha reclamado: el arranque se detuvo por drift |

## Tests

| Check | Fails against the current tree? | Observed at base |
| :--- | :--- | :--- |
| F1: un `TimeoutError` de Playwright en un chat se registra como `failed` y el recorrido sigue | **Yes** | El error sale de `_export_one_ref` |
| F1: con la sesión perdida, el error se relanza | **No**, protege el comportamiento actual | Todo error de Playwright se propaga |
| F1: el motivo guardado no contiene el mensaje de Playwright | **Yes** | No se registra ningún resultado |
| F2: un journal cortado, reanudado y ampliado se lee completo | **Yes** | `ValueError` en `read_journal` |
| F3: una página sin filas de mensajes da `truncated` | **Yes** | `unproven`, `export-one` sale con `0` |
| F4: una ejecución con un chat `truncated` sale con `3` y el chat se reintenta | **Yes** | Sale con `0` y el chat se omite |
| F5: `--resume --limit 1` conserva como `exported` un chat ya exportado fuera del límite | **Yes** | Queda como `skipped` |
| F6: una segunda cabecera `converged` sustituye a la primera `unconverged` | **Yes** | Queda `unconverged`, sale con `3` |
| F7: dos ficheros del mismo chat se consolidan según el manifiesto | **Yes** | Sale con `2` |
| F4: un reintento `failed` no borra una exportación `truncated` anterior | **Yes** | Gana el último resultado |
| F8: en un grupo, una etiqueta distinta del título sin cola ni check da `unknown` | **Yes** | Da `me` |
| F9: dos filas con el mismo título en una ventana dan `duplicate_titles` 1 y código `3` | **Yes** | 3 filas dan 2 chats y `converged` |
| F10: exportación, journal, índice, manifiesto y corpus se crean con `0600` | **Yes** | Se crean con `0644` |
| F11: un chat que subió a la cabecera se encuentra | **Yes** | Las 3 posiciones difieren en 2 filas |

`test_a_truncated_chats_harvest_does_not_alone_cause_exit_incomplete`
(`tests/test_export_all.py:240`) fija el comportamiento que F4 cambia: se
invierte en el mismo commit. `test_a_journal_with_two_resume_headers_keeps_the_first`
(`tests/test_journal.py:85`) debe seguir pasando sin cambios en `started_at`.

## Verification

| Command | Expected |
| :--- | :--- |
| `.venv/bin/python -m pytest -q` | 0 fallos |
| `.venv/bin/ruff check .` | Código `0` |
| `python3 .agents/scripts/detect_drift.py` | Código `0` |
| `git grep -nE 'data/[A-Z][a-z]+_[A-Za-z_]+_20[0-9]{6}T'` | Sin resultados; en `c5ea125` devuelve 4 líneas |
| `git check-ignore --no-index .claude/commands/wa-export.md .cursor/commands/wa-export.md` | Código `1`, sin resultados |
| `export-all --limit 3`, `--resume` y `consolidate` contra WhatsApp real | Lo ejecuta el operador antes del cierre |

## Documentary impact (T5)

| Document | Change |
| :--- | :--- |
| ADR nuevo | `ADR-0008`: consolidación según manifiesto (F7), ejecuciones incompletas (F3, F4, F9) y remitente en grupos (F8) |
| `EXTRACTOR_BLUEPRINT.md`, `README.md`, `RUNBOOK.md` | Filas 18 a 20 |
| `CHANGELOG.md` | Entradas de cierre del sprint |

## Out of scope

| Exclusion | Destination |
| :--- | :--- |
| Reescritura del historial de git y vuelta a público | Paso posterior al merge, no una fila de § Work: cambia todos los SHA. Se prepara y comprueba en una copia; el push lo hace el operador. El repositorio no se publica antes |
| Reclasificar los mensajes de grupo de exportaciones ya escritas | Exige volver a exportar esos chats |
| Si `_row_body` incluye el texto citado de una respuesta | Sin medir. El operador lo comprueba en la prueba real con un chat que tenga una respuesta citada |

## Abort criterion

Detener el sprint y volver a Planning si ocurre algo de esto:

1. F1 no puede distinguir un fallo de un chat de una sesión perdida.
2. La prueba real muestra que F3 marca como `truncated` chats con mensajes visibles.
3. Algún fichero existente en `data/` tendría que reescribirse.

## Approval — `triple_lock` lock 1

| Field | Value |
| :--- | :--- |
| **Approved by** | Human, attended, chat |
| **Date** | 2026-12-29 |
| **Plan commit at approval** | El commit que añade este fichero |
| **Remaining locks** | Active Sprint · QA + Tester verdicts · Human OK at close |
