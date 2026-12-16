# CLAUDE.md

This file provides guidance to Claude when working in this project.

## What This Is

This is a **plugin for Claude** that connects to Business Online (BO/iQS Online) — a business platform for CRM, projects, HR, and quality management (QHSE), built on Microsoft 365. With this plugin installed, Claude can read and work with your BO data directly through natural conversation.

There is nothing to build, install, or configure locally. The connection to BO runs in the cloud.

## What the User Can Ask Claude to Do

- Look up customers, contacts, and sales leads
- Review the sales pipeline and qualify leads (MEDDIC)
- Check project status, budgets, and milestones
- Create and follow up on NCR reports (avvik/quality deviations)
- Get a dashboard overview across all modules (`/bo:status`)
- Design new QCP (Quality Control Plan) templates with `/bo:qcp` — guided business-process consultation that produces a `<Title>.txt` in the exact shape QCPAdmin stores (the editor's own JSON body), uploaded over the empty file QCPAdmin creates for a new QCP, plus a rationale doc that carries the binding. Supports greenfield design, migration from existing process docs (BPMN, Word, PDF, screenshots) and continuation from a `.txt` taken out of the QCP library.
- Design new checklist/form templates with `/bo:checklist` — guided forms consultation that produces a `.checklist.json` ready for import into the Template Manager, plus an import-guide with the name/code/category/project-type metadata. Supports greenfield design and migration from existing forms (Word, PDF, Excel, photos of paper forms).
- Design or migrate risk assessment templates with `/bo:risk` — guided hazard identification that produces a `.ra.json` ready for import into the QHSE risk-assessment template manager, plus a rationale doc. The usual starting point is a customer's Excel risk register. Requires the tenant's `Copy vocabulary` manifest as a second input.
- Design, migrate or continue business-process diagrams with `/bo:process` — guided consultation (roles as lanes, stages as phases, steps, decisions, hand-offs) that produces a `.diagram.json` ready for import on the Diagram tab in BO Atlas Studio, plus a rationale doc, and on request a short process description in plain Markdown for pasting into the UI. Three ways in: a conversation, an existing procedure document / BPMN / drawing / meeting notes, or a `.diagram.json` exported from Atlas (continuation).
- Maintain the risk-assessment vocabularies with `/bo:vocabulary` — guided consultation that produces a `.vocabularies.json` ready for `Import vocabularies` in the QHSE risk-assessment configuration (risk sources, barrier library, compliance obligations; the other four lists are read-only), plus a rationale doc that says what the import preview will show. Three ways in: the "add these first" terms from a `/bo:risk` session, a document (hazard list, control catalogue, legal register), or the tenant's own `Export all vocabularies` file edited row by row (including a Norwegian-name backfill). Requires that export as its gate.
- Ask questions about how Business Online works (HR, onboarding, processes)

## How the Plugin Is Organized

- `skills/` — Workflows and module guides. The six design workflows are skills so they load when the request matches, without a slash command. Descriptions say when to use them:
  - `status/` — Dashboard across pipeline, projects, and open NCRs
  - `qcp/` — QCP template design, migration, and continuation (assets in `assets/qcp/`)
  - `checklist/` — Checklist and form templates (assets in `assets/checklist/`)
  - `risk/` — Risk-assessment templates, usually from an Excel register (assets in `assets/risk/`)
  - `process/` — Process diagrams for BO Atlas (assets in `assets/process/`)
  - `vocabulary/` — Risk sources, barrier library, compliance obligations (assets in `assets/vocabulary/`)
  - `bo-crm/` — Customers, contacts, leads, pipeline, MEDDIC qualification
  - `bo-project/` — Projects, departments, types, dashboards
  - `bo-hr/` — HR and personnel guidance (read-only — **no live data access yet**)
  - `bo-khms/` — QHSE: NCR/avvik reporting, quality management
  - `bo-guide/` — General platform overview and architecture
- `commands/` — Thin aliases for the six workflow skills, kept so `/bo:status` and the other slash names still resolve. Marked `disable-model-invocation` so they do not compete with the skills.
- `hooks/hooks.json` — SessionStart brief, and a UserPromptSubmit hint when a file is attached. Runs in Claude Code and in Cowork on the computer. Ignored in ordinary claude.ai chat.
- `agents/bo-assistant.md` — A BO specialist persona that knows all modules
- `scripts/` — Release checks, not runtime: `check-schema-sync.sh` (vendored schemas and interfaces still match upstream), `check-qcp-template.mjs` (will a QCP `<Title>.txt` open in QCPAdmin as the QCP it describes), `check-ra-vocabulary.mjs` (will a `.ra.json` import without hand reconciliation; optionally with a not-yet-imported vocabulary file as overlay), `check-ra-vocabularies.mjs` (will a `.vocabularies.json` import as the creates and updates it describes, and what will the preview show) and `check-process-diagram.mjs` (will a `.diagram.json` import as the diagram it describes, and what will the Atlas review dialog say)
- `docs/brukermanual/` — 63 Norwegian user manual files organized by module. Skills reference these for detailed guidance.

## Data Connections

Claude connects to BO through 4 cloud services (48 tools total):

| Service | What it covers | Tools |
|---------|---------------|-------|
| CRM | Companies, contacts, quality checkpoints, activity log | 15 |
| Leads | Sales leads, pipeline overview, quality checkpoints, activity log | 14 |
| Projects | Projects, departments, types, quality checkpoints, activity log | 15 |
| NCR | Non-conformance reports — list, view, create, update | 4 |

All connections are pre-configured on the Claude tenant. No API keys or tokens are needed locally.

## User Configuration

The plugin asks users for two optional settings when enabled:

- **`BO_COMPANY_NAME`** — The user's company name. When set, use it in dashboards and reports instead of generic text.
- **`BO_LANGUAGE`** — Preferred language (`no` = norsk, `en` = english). Defaults to `no`. Respect this setting for all responses.

These are available as `${BO_COMPANY_NAME}` and `${BO_LANGUAGE}` in skills and commands.

## Important Rules for Claude

- **Language**: Follow `BO_LANGUAGE` setting. If not set, respond in Norwegian when the user writes in Norwegian.
- **Always confirm before changing data**: Never create, update, or delete records without asking the user first.
- **HR has no live data**: The bo-hr skill only provides guidance and documentation. Do not attempt to call HR APIs — they don't exist yet.
- **IDs are GUIDs**: All record identifiers (companies, contacts, leads, projects, NCRs) are GUIDs.
- **A QCP is the editor's stored body, not an exchange file**: `/bo:qcp` writes `<Title>.txt` in the shape QCPAdmin reads back (`qcpTitle`, `processPhases[].processDetails[]`), never the `.qcp.json` exchange format, which the editor cannot open. The file name is the title plus `.txt`, phase ids and checkpoint ids are unique integers with `LPID`/`LPDID` equal to the highest in use, phase `sortOrder` is 1-based and checkpoint `sortOrderDetails` 0-based, descriptions are HTML, trigger `Action` values are English with the matching `ActionIcon`, `relevantDocs_forms_links` is derived (form links first), and every dependency is mirrored in `statusInformations.dependencies`. The binding (list, column, type value) is not in the file; it goes in the rationale doc and is entered in QCPAdmin by hand. When continuing a `.txt` from a tenant, keep every existing id.
- **Risk assessments need the tenant's vocabulary manifest**: `/bo:risk` cannot author risk sources, exposure targets or scores without the `Copy vocabulary` export from the destination tenant. Never substitute the bundled reference example in `assets/risk/examples/` — it is a *different* tenant, and authoring against it produces words that look right and import into empty columns. Never read the acceptance limit or risk-band colours out of a customer's spreadsheet, and never compute S×K.
- **Vocabulary files are additive and keyed, and the export is the gate**: `/bo:vocabulary` writes only `riskSources`, `barrierLibrary` and `complianceObligations` in the `bo-ra-vocabularies` v1 format, never the four export-only lists. It needs the tenant's `Export all vocabularies` file, not the `/bo:risk` manifest, which cannot be imported. A key is never regenerated or changed; an update copies it from the export. `key` and `name` go on every row and `description` on every barrier row, sparse update or not. Omitting a field preserves it, `null` clears it, an empty string is refused, and `active: false` is written only when the user retires an entry. Never invent a Lovdata identifier; omit `reference` and flag it. The schema in `assets/vocabulary/` is provisional (derived from the bo-ra handoff while the feature was in peer review) and is replaced by the vendored upstream copy when it lands.
- **Process diagrams carry the drawing only, and continuation keeps ids**: `/bo:process` never writes triggers, links, RACI or ISO mappings into a `.diagram.json`; they are authored in Atlas afterwards. When continuing an Atlas export, every step id (including `unlinked:` ones), lane id and phase id is kept exactly, with `schema_version` `1.1` whenever a phase id is present, and all coordinates are stripped the moment a step, lane, phase or annotation is added or moved. A phase id is never invented: a file written from scratch says `1.0` and has none, and a phase without one is matched by title, so renaming it is a delete plus a create.
- **Doc references use `${CLAUDE_SKILL_DIR}`**: Skills point to user manual files via relative paths from the skill directory. Keep this pattern when editing skills.

## When Something Goes Wrong

If an MCP tool call fails or times out:
1. Tell the user which service is unavailable (Customer, Leads, Projects, or NCR)
2. Suggest what they can try: wait a moment and retry, or check with their BO administrator
3. Continue helping with the modules that are still working — one service being down does not affect the others
4. For HR questions, remember there are no MCP tools — use the documentation in `docs/brukermanual/` instead

## Updating the User Manual

The user manual files in `docs/brukermanual/` are sourced from https://docs.business-online.no. To refresh, use the fetch script (not included in this repo — ask a BO developer for the latest version).
