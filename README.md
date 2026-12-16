# BO Plugin for Claude

> Bring Business Online (BO) into your Claude workflow — CRM, Projects, HR, and QHSE at your fingertips.

## What is this?

A Claude plugin that connects to Business Online's MCP servers, giving Claude direct access to your business data. Ask Claude to check your pipeline, create NCR reports, look up customers, or review project status — all from your editor.

## Features

🎯 **CRM** — Companies, contacts, leads, MEDDIC qualification, pipeline dashboard  
📊 **Projects** — Project tracking, departments, milestones, budgets  
👥 **HR** — Employee management, absence tracking, onboarding guidance  
🛡️ **QHSE** — NCR/avvik management, incident reporting, corrective actions  
🔗 **M365** — Built for SharePoint/Teams/Outlook integration  

## Installation

### Prerequisites
- [Claude Code](https://code.claude.com) v1.0.33+
- BO MCP servers configured on your Claude tenant

### Install from GitHub
```bash
claude plugin install github:iQubeS/bo-claude-plugin
```

On Claude Code 2.1.275 or later, once this repo is added as a marketplace:

```
/plugin install bo --marketplace iQubeS/bo-claude-plugin
```

MCP servers are configured as remote MCPs on the Claude tenant — no local token setup needed.

### Setting Up Auto-Sync (Webhook)

To keep the plugin automatically updated when changes are pushed to this repo:

1. Go to your Claude plugin settings and find the `bo` plugin
2. Click **"Configure webhook"** — this uses the Claude GitHub App to create a webhook on the repo
3. The first time, you may need to **approve a new GitHub permission** for the Claude GitHub App
4. Once enabled, any push to the default branch will automatically sync plugin changes to your Claude tenant

> **Private repos**: This works with private GitHub repos. The Claude GitHub App must have access to the repo — configure this under GitHub `Settings → Integrations → GitHub Apps → Claude → Configure → Repository access`.

## Usage

You do not have to type a slash command. Each workflow is a skill, and the skill's description says **when** to use it. Claude loads that skill when the request matches: a question about the pipeline, an uploaded risk register, a Word procedure, a photo of a paper form. The slash names still work when you want them.

```
/bo:status              # Dashboard: pipeline, projects, open NCRs
/bo:qcp                 # Design or migrate a QCP → <Title>.txt
/bo:checklist           # Design or migrate a checklist/form → .checklist.json
/bo:risk                # Design or migrate a risk assessment → .ra.json
/bo:process             # Design, migrate, or continue a process diagram → .diagram.json
/bo:vocabulary          # Maintain risk sources, barriers, obligations → .vocabularies.json
/bo:bo-crm              # CRM: companies, contacts, leads
/bo:bo-project          # Projects, departments, milestones
/bo:bo-hr               # HR guidance (no live data)
/bo:bo-khms             # NCR / avvik
/bo:bo-guide            # How the platform fits together
```

The six files in `commands/` are thin aliases for the skills of the same name. `claude plugin validate` registers both, for example the skill `bo:status` and the command `bo:status`. Each alias is marked `disable-model-invocation`, so a normal request matches the skill description rather than the stub. Typing the slash name runs whichever entry the host binds to that name. The stub's only instruction is to read and follow the skill file, so both paths do the same work.

### Design commands

Five guided consultants turn a conversation into an import-ready file:

- **`/bo:qcp`** — a business-process consultant. It interviews you about a process, challenges cargo-cult steps, references domain-relevant standards (ISO, GDPR, ITIL…), and produces a `<Title>.txt` in the exact shape **QCPAdmin** stores (plus a process-rationale doc carrying the binding), uploaded into the QCP document library over the empty file QCPAdmin creates for a new QCP.
- **`/bo:checklist`** — a forms/data-collection consultant. It interviews you about a checklist or form, challenges weak questions and wrong field types, and produces a `.checklist.json` (plus an import-guide with the name/code/category/project-type metadata) ready to import into the **Template Manager**.
- **`/bo:risk`** — a risk-assessment consultant. Most sessions start with a customer's Excel register: it reads the workbook, calibrates their scale against your tenant's, translates their vocabulary, challenges weak hazard entries, and produces a `.ra.json` (plus a rationale doc) ready to import into the **QHSE risk-assessment template manager**.
- **`/bo:process`** — a process-diagram consultant. It draws out one process as a swimlane diagram (roles as lanes, stages as phases, steps, decisions, hand-offs), from a conversation, from an existing procedure document, BPMN export, drawing or meeting notes, or as a continuation of a diagram exported from **BO Atlas**. Produces a `.diagram.json` (plus a rationale doc) ready to import on the **Diagram tab in Atlas Studio**, and on request a short process description in plain Markdown for pasting into the UI.
- **`/bo:vocabulary`** — a risk-vocabulary consultant. It maintains the three lists the RA import can write — risk sources, the barrier library and compliance obligations — from the "add these first" terms a `/bo:risk` session found, from a hazard list, control catalogue or legal register, or from the tenant's own export edited row by row. Produces a `.vocabularies.json` (plus a rationale doc that says what the import preview will show) ready for **Import vocabularies** in the QHSE risk-assessment configuration.

All five support **greenfield** design (consultative interview) and **migration** from existing documents — BPMN/Word/PDF/screenshots for QCP; Word/PDF/Excel/photos of paper forms for checklists; Excel/CSV/Word/PDF registers for risk; procedures, BPMN, drawings and meeting notes for process diagrams; hazard lists, control catalogues and legal registers for vocabularies — and render a live preview as you build. `/bo:process` and `/bo:vocabulary` additionally support **continuation**: start from a file the product exported, change it, and import it back without losing what the product holds.

#### `/bo:risk` needs one extra input

Almost everything in a risk assessment is keyed to your tenant: effect categories, the
consequence and probability ladders (which **differ per category**), risk sources and
exposure targets. So the command asks for a **vocabulary manifest** — the `Copy vocabulary`
export from your RA template manager — before it will author any of them. Without it the
failure is silent: a word that nearly matches resolves to nothing and the risk imports
with an empty column.

**Barriers import too**, as of 2026-08-18 — but as references into your own
`barrierLibrary`, never as free text. Your register's `Tiltak` sentence is used to *choose*
the library entry and is then discarded, because the library's own wording is what lands on
the risk, so one control is one sentence and the actions view can group it across risks and
projects. Every imported barrier arrives **planned**, which means a freshly imported
template shows its risks as *residual not established* until somebody records that a
control is actually in place. That is the system working, not a defect.

Two things it deliberately will not do. It never reads the acceptance limit or the
risk-band colours, even when your spreadsheet shows them, because an author who can see
where the line falls scores the screen rather than the hazard. And it never claims a
control is in place — `status`, `verifiedDate`, `verifiedBy` and `documentReference` on a
barrier fail the whole file by design. Residual scores remain impossible for the same
reason: a residual needs a control recorded as established, and imported ones never are.

Before importing, you can check a file resolves cleanly:

```bash
node scripts/check-ra-vocabulary.mjs my-template.ra.json my-manifest.json
```

#### `/bo:vocabulary` maintains the words `/bo:risk` resolves against

The RA feature has two exports that look alike and are not interchangeable. The
**template-authoring manifest** is what `/bo:risk` reads; it cannot be imported. The
**Export all vocabularies** file (`bo-ra-vocabularies` v1) is what `/bo:vocabulary` reads
and what **Import vocabularies** accepts back, edited down to the three lists it can
write. The import is additive: it matches on stable keys, creates what is new, shows every
field-level change and leaves updates unselected until the administrator ticks them, and
never deletes.

Three uses. When a `/bo:risk` session ends with hazard terms or controls the tenant lacks,
the command turns that hand-off table into the import file. When a company's hazard list,
control catalogue or legal register lives in Excel, it becomes configuration. And since most
tenants' risk sources and barriers carry no Norwegian names, a one-time backfill of
`nameNb` lets Norwegian terms resolve in `/bo:risk` without translation.

Two things it will not do. It never regenerates or changes a key, because the key is how
the import knows an entry is the same one. And it never writes a Lovdata identifier the
user has not supplied or confirmed.

Before importing, you can check a file and see what the preview will show; and a template
can be checked with a not-yet-imported vocabulary file as an overlay:

```bash
node scripts/check-ra-vocabularies.mjs my-change.vocabularies.json ra-vocabularies.json
node scripts/check-ra-vocabulary.mjs my-template.ra.json my-manifest.json my-change.vocabularies.json
```

The schema under `assets/vocabulary/` is provisional: it was derived from bo-ra's handoff
document while the feature was in peer review, and is replaced by the vendored upstream
copy when that lands.

#### `/bo:process` and BO Atlas

The diagram file is the exchange format of BO Atlas itself: it carries **the drawing and
only the drawing** (lanes, phases, steps, connectors, notes). Triggers, links, work files,
RACI, ISO mappings and the process definition are authored in Atlas afterwards, and an
import never touches them. Import goes into whichever process is open on the Diagram tab,
is reviewed before it applies (removals first), and is never saved by itself.

Two rules carry continuation mode. Ids from an export are how Atlas knows a step, lane or
phase is the same one, so the command keeps every one of them; a lost step id means a
deleted and recreated step with its triggers and links gone, and a lost phase id (schema
1.1) means a renamed phase imports as a removed and an added one. The command never invents
a phase id: a file written from scratch says `1.0`. And coordinates are all-or-nothing:
the command never writes them for a new diagram, and strips the exported set the moment a
step is added or moved, because Atlas refuses a kept position that falls outside the lane
the step now names, and would honour whatever number was invented for a new step.

Before importing, you can check a file, and in continuation mode see what the Atlas
review dialog will say:

```bash
node scripts/check-process-diagram.mjs my-process.diagram.json
node scripts/check-process-diagram.mjs my-process.diagram.json the-export.diagram.json
```

Or just ask Claude naturally:
- "Vis meg salgspipelinen"
- "Opprett et avvik for kvalitetsproblemet på prosjekt X"
- "Hva er status på aktive prosjekter?"
- "Slå opp Acme Corp og vis siste aktivitet"

## Architecture

```
bo-claude-plugin/
├── .claude-plugin/
│   ├── plugin.json          # Plugin manifest
│   └── marketplace.json     # Marketplace distribution config
├── skills/
│   ├── status/SKILL.md      # Dashboard. Loads when the user asks how things stand
│   ├── qcp/SKILL.md         # QCP design, migration, continuation
│   ├── checklist/SKILL.md   # Checklist and form templates
│   ├── risk/SKILL.md        # Risk-assessment templates, including Excel registers
│   ├── process/SKILL.md     # Process diagrams for BO Atlas
│   ├── vocabulary/SKILL.md  # Risk sources, barrier library, obligations
│   ├── bo-crm/SKILL.md      # CRM module (companies, contacts, leads)
│   ├── bo-project/SKILL.md  # Project module
│   ├── bo-hr/SKILL.md       # HR module (guidance only)
│   ├── bo-khms/SKILL.md     # QHSE / NCR
│   └── bo-guide/SKILL.md    # Platform guide
├── commands/
│   ├── status.md            # Thin alias for the status skill (/bo:status)
│   ├── qcp.md               # Thin alias for the qcp skill
│   ├── checklist.md         # Thin alias for the checklist skill
│   ├── risk.md              # Thin alias for the risk skill
│   ├── process.md           # Thin alias for the process skill
│   └── vocabulary.md        # Thin alias for the vocabulary skill
├── hooks/
│   ├── hooks.json           # SessionStart and UserPromptSubmit
│   ├── run-hook.sh          # POSIX launcher (python3, python, or py -3)
│   ├── bo-hook.py           # Context text and file routing
│   └── session-context.txt  # Static brief used at session start
├── agents/
│   └── bo-assistant.md      # BO specialist agent (48 tools)
├── assets/
│   ├── qcp/                 # QCP schema, examples, artifact & rationale templates
│   ├── checklist/           # Checklist schema, examples, artifact & import-guide templates
│   ├── risk/                # RA schemas (vendored + manifest), examples, artifact,
│   │                        #   rationale template, Norwegian column lexicon
│   ├── process/             # Atlas diagram schema (vendored), example, modelling lexicon,
│   │                        #   artifact & rationale templates
│   └── vocabulary/          # Vocabulary maintenance schema (provisional), synthetic examples,
│                            #   lexicon, artifact & rationale templates
├── scripts/
│   ├── check-schema-sync.sh      # Vendored schemas still match upstream?
│   ├── check-ra-vocabulary.mjs   # Will this .ra.json import without reconciliation?
│   ├── check-ra-vocabularies.mjs # Will this .vocabularies.json import as described, and what will the preview show?
│   └── check-process-diagram.mjs # Will this .diagram.json import as the diagram it describes?
├── test/
│   ├── checklist/           # Schema-coverage fixture for /bo:checklist
│   ├── risk/                # Coverage + known-bad fixtures for /bo:risk
│   ├── process/             # Coverage, known-bad and continuation fixtures for /bo:process
│   └── vocabulary/          # Coverage, known-bad and seed-destination fixtures for /bo:vocabulary
├── docs/
│   ├── brukermanual/        # Norwegian user manual (63 files)
│   └── qa/                  # Manual QA logs for the design commands
├── .claude/
│   └── rules/               # Module-specific Claude rules
├── CLAUDE.md                 # Plugin instructions for Claude
├── CHANGELOG.md              # Version history
├── LICENSE                   # Proprietary license
└── README.md
```

## MCP Servers

The plugin uses 4 BO MCP servers (48 tools) configured as remote MCPs on the Claude tenant:

| Server | Tools | Scope |
|--------|-------|-------|
| CRM | 15 | Companies, contacts, QCPs, timeline |
| Leads | 14 | Leads, pipeline overview, QCPs, timeline |
| Projects | 15 | Projects, departments, types, QCPs, timeline |
| NCR | 4 | NCR cards (list, get, create, update) |

## Claude Code, Cowork, and claude.ai

The same plugin folder loads a different subset of components on each surface. This table follows [Plugin feature support across platforms](https://claude.com/docs/plugins/platform-support).

| Component | claude.ai chat | Cowork | Claude Code |
| --- | --- | --- | --- |
| Skills (`skills/<name>/SKILL.md`) | Loaded. Claude applies a skill when the task fits, and the `/` menu can pick one. | Loaded | Loaded. `/bo:<name>` runs it. |
| Commands (`commands/*.md`) | Loaded as skills | Loaded. Type `/bo:<name>`. | Loaded |
| Hooks (`hooks/hooks.json`) | Ignored, except in a conversation with the unified Claude experience | Run when the Cowork session is on your computer | Run |
| Agents | Ignored, except in the unified experience | Loaded | Loaded |

Skill descriptions are what make the plugin proactive in chat, where hooks do not run. The descriptions name the situation (an uploaded risk register, a Word procedure, a dashboard question), not only the file the skill produces.

### What the hooks do

Hooks are registered for the whole session, not only after a skill runs. Both are command hooks in `hooks/hooks.json`, with `"shell": "bash"`, and both run `hooks/run-hook.sh`.

- **SessionStart** adds a short brief: what Business Online is, which connectors exist (CRM, Leads, Projects, NCR; HR has no live data), which skills exist, and when each one fits. It runs for a new session and again after resume, `/clear`, compaction, and fork. Plain text on stdout is the context. When `BO_COMPANY_NAME` or `BO_LANGUAGE` is set, the brief names the value from `CLAUDE_PLUGIN_OPTION_BO_COMPANY_NAME` and `CLAUDE_PLUGIN_OPTION_BO_LANGUAGE`.
- **UserPromptSubmit** stays quiet unless the user attached a file or named one in the prompt. A spreadsheet points at the risk skill, or the checklist skill when the wording is a form. A hazard list, control catalogue, or legal register points at vocabulary. A Word procedure, PDF, or BPMN points at process or qcp. A `.diagram.json` points at process. Pasted text inside `<pasted_content>` is not treated as a file. A prompt that starts with `/` is left alone, because the slash command is already running. The `attachments` array on this event needs Claude Code v2.1.348 or later. Older versions still match a filename written in the prompt.

### Limits of the hooks

- The router is `hooks/bo-hook.py` (Python 3, standard library only). The launcher tries `python3`, then `python`, then `py -3`. With none of those, SessionStart still prints `hooks/session-context.txt`, and a prompt that names a file gets a shorter hint from the shell.
- On Windows, `"shell": "bash"` uses Git Bash. Without Git Bash, Claude Code runs the hook in PowerShell and this script can fail. The skills still trigger from their descriptions.
- A failing hook exits 0 and prints nothing, so it does not block the prompt.
- Ordinary claude.ai chat ignores hooks. File routing there depends on the skill descriptions.
- This plugin has no top-level `bin/` directory. claude.ai and Cowork refuse to install a plugin that has one.

## Security

- All data is tenant-scoped via remote MCP servers
- Each skill has explicit `allowed-tools` restricting access to only its relevant MCP tools
- The plugin confirms before creating or modifying records
- No tokens or secrets are stored in this repository

## License

Proprietary — Business Online AS
