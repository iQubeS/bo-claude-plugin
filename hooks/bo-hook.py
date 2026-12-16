#!/usr/bin/env python3
"""SessionStart context and UserPromptSubmit file routing for the BO plugin.

Standard library only. Hook JSON arrives on stdin. Context is plain text on
stdout. Exit 0 always: a bad payload must not block the user's prompt.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONTEXT_PATH = os.path.join(HERE, "session-context.txt")

PASTED = re.compile(
    r"<pasted_content\b[^>]*>.*?</pasted_content>",
    re.IGNORECASE | re.DOTALL,
)

FILENAME = re.compile(
    r"(?i)(?<![A-Za-z0-9_./-])"
    r"([A-Za-z0-9_\u00c6\u00d8\u00c5\u00e6\u00f8\u00e5]"
    r"[\w\u00c6\u00d8\u00c5\u00e6\u00f8\u00e5 .()-]{0,120}?"
    r"\.(?:xlsx|xls|xlsm|csv|ods|tsv|docx|doc|odt|rtf|pdf|bpmn|"
    r"png|jpe?g|gif|webp|tiff?|heic|txt|"
    r"diagram\.json|checklist\.json|ra\.json|vocabularies\.json))"
)

MEDIA_EXT = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    "text/csv": ".csv",
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/msword": ".doc",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/tiff": ".tiff",
}

# Longer phrases first so a count is about intent, not overlapping stems.
KEYWORDS = (
    ("vocabulary", (
        "barrierebibliotek", "barrier library", "farekilde", "risk source",
        "compliance obligation", "legal register", "lovregister",
        "kontrollkatalog", "control catalogue", "control catalog",
        "ordliste", "vocabular",
    )),
    ("checklist", (
        "sjekkliste", "checklist", "vernerunde", "egenkontroll", "befaring",
        "inspeksjon", "inspection", "skjema", "sja",
    )),
    ("risk", (
        "risikoregister", "risikovurdering", "risk register", "risk assessment",
        "ros-analyse", "ros analyse", "risiko", "hazard",
    )),
    ("qcp", (
        "kvalitetskontrollplan", "kvalitetskontroll", "quality control plan",
        "quality control", "kontrollplan", "qcp",
    )),
    ("process", (
        "prosessdiagram", "prosessbeskrivelse", "prosedyre", "procedure",
        "swimlane", "flytskjema", "møtereferat", "meeting notes", "bpmn",
    )),
)

DIRECT = {
    "diagram": "Use the process skill. This is continuation of a diagram exported from BO Atlas.",
    "checklist_json": "Use the checklist skill. This file is a checklist template.",
    "ra": "Use the risk skill. This file is a risk-assessment template. It still needs the tenant's Copy vocabulary manifest.",
    "vocab": "Use the vocabulary skill. This file is a vocabulary export or an import file for risk sources, barriers, and obligations.",
}

DEFAULTS = {
    "spreadsheet": (
        "Use the risk skill when it is a risk register (that skill needs the tenant's "
        "Copy vocabulary manifest). Use the checklist skill when it is a form or checklist."
    ),
    "word": (
        "Use the process skill when it is a procedure to draw as a swimlane diagram. "
        "Use the qcp skill when it is a quality control plan."
    ),
    "pdf": (
        "Use the process skill when it is a procedure to draw as a swimlane diagram. "
        "Use the qcp skill when it is a quality control plan. "
        "Use the checklist skill when it is a form."
    ),
    "bpmn": (
        "Use the process skill when it should become a swimlane diagram. "
        "Use the qcp skill when it should become a quality control plan."
    ),
    "image": (
        "Use the checklist skill when it is a photo of a paper form. "
        "Use the process skill or the qcp skill when it is a screenshot of a procedure or a diagram."
    ),
    "txt": (
        "A .txt taken from the QCP library is continuation for the qcp skill. "
        "Notes or a procedure in .txt fit the process skill."
    ),
}

FOCUSED = {
    "spreadsheet": ("risk", "checklist", "vocabulary"),
    "word": ("process", "qcp", "checklist"),
    "pdf": ("process", "qcp", "checklist"),
    "bpmn": ("process", "qcp"),
    "image": ("checklist", "process", "qcp"),
    "txt": ("qcp", "process"),
}

WINNER = {
    "risk": "Use the risk skill. It needs the tenant's Copy vocabulary manifest before it writes a .ra.json.",
    "checklist": "Use the checklist skill.",
    "vocabulary": "Use the vocabulary skill. It needs the tenant's Export all vocabularies file.",
    "process": "Use the process skill.",
    "qcp": "Use the qcp skill.",
}


def session_text():
    with open(CONTEXT_PATH, encoding="utf-8") as handle:
        text = handle.read().rstrip()
    company = os.environ.get("CLAUDE_PLUGIN_OPTION_BO_COMPANY_NAME", "").strip()
    language = os.environ.get("CLAUDE_PLUGIN_OPTION_BO_LANGUAGE", "").strip()
    lines = [text]
    if company:
        lines.append("BO_COMPANY_NAME is %s." % company)
    if language:
        lines.append("BO_LANGUAGE is %s." % language)
    return "\n".join(lines) + "\n"


def visible_prompt(prompt):
    if not isinstance(prompt, str):
        return ""
    return PASTED.sub(" ", prompt)


def classify_name(name):
    lower = name.lower().strip()
    if lower.endswith(".diagram.json"):
        return "diagram"
    if lower.endswith(".checklist.json"):
        return "checklist_json"
    if lower.endswith(".ra.json"):
        return "ra"
    if lower.endswith(".vocabularies.json"):
        return "vocab"
    for ext, kind in (
        (".xlsx", "spreadsheet"),
        (".xlsm", "spreadsheet"),
        (".xls", "spreadsheet"),
        (".csv", "spreadsheet"),
        (".ods", "spreadsheet"),
        (".tsv", "spreadsheet"),
        (".docx", "word"),
        (".doc", "word"),
        (".odt", "word"),
        (".rtf", "word"),
        (".pdf", "pdf"),
        (".bpmn", "bpmn"),
        (".png", "image"),
        (".jpg", "image"),
        (".jpeg", "image"),
        (".gif", "image"),
        (".webp", "image"),
        (".tif", "image"),
        (".tiff", "image"),
        (".heic", "image"),
        (".txt", "txt"),
    ):
        if lower.endswith(ext):
            return kind
    return ""


def label_for(name, kind):
    base = os.path.basename(name.strip()) if name else ""
    if base:
        return base
    return {
        "spreadsheet": "a spreadsheet",
        "word": "a Word document",
        "pdf": "a PDF",
        "bpmn": "a BPMN file",
        "image": "an image",
        "txt": "a text file",
        "diagram": "a .diagram.json",
        "checklist_json": "a .checklist.json",
        "ra": "a .ra.json",
        "vocab": "a .vocabularies.json",
    }.get(kind, "a file")


def files_from(data, prompt):
    found = []
    seen = set()
    attachments = data.get("attachments")
    if isinstance(attachments, list):
        for item in attachments:
            if not isinstance(item, dict):
                continue
            path = item.get("file_path") or item.get("path") or item.get("filename") or item.get("name") or ""
            if not isinstance(path, str):
                path = ""
            kind = classify_name(path)
            if not kind:
                media = item.get("media_type") or ""
                ext = MEDIA_EXT.get(str(media).lower(), "")
                if ext:
                    kind = classify_name("attached" + ext)
                    if not path:
                        path = "attached" + ext
            if not kind and (item.get("type") in ("document", "image")):
                kind = "image" if item.get("type") == "image" else ""
            if not kind:
                continue
            key = (kind, os.path.basename(path).lower())
            if key in seen:
                continue
            seen.add(key)
            found.append((path, kind))
    for match in FILENAME.finditer(prompt):
        name = match.group(1).strip()
        kind = classify_name(name)
        if not kind:
            continue
        key = (kind, os.path.basename(name).lower())
        if key in seen:
            continue
        seen.add(key)
        found.append((name, kind))
    return found


def scores(prompt):
    text = prompt.lower()
    totals = {}
    for family, phrases in KEYWORDS:
        count = 0
        for phrase in phrases:
            # Short tokens stay whole words. Longer ones keep a Norwegian
            # inflection, so "prosedyren" and "vernerunden" still count.
            if len(phrase) <= 4:
                pattern = r"(?<!\w)%s(?!\w)" % re.escape(phrase)
            else:
                pattern = r"(?<!\w)%s" % re.escape(phrase)
            count += len(re.findall(pattern, text))
        if count:
            totals[family] = count
    return totals


def advice_for(kind, prompt_scores):
    if kind in DIRECT:
        return DIRECT[kind]
    relevant = FOCUSED.get(kind, ())
    ranked = [(prompt_scores.get(name, 0), name) for name in relevant]
    ranked.sort(reverse=True)
    best_count, best_name = ranked[0] if ranked else (0, "")
    second = ranked[1][0] if len(ranked) > 1 else 0
    if best_count > 0 and best_count > second:
        return WINNER[best_name]
    return DEFAULTS.get(kind, "Pick the skill whose description matches the file.")


def route(data):
    prompt = visible_prompt(data.get("prompt"))
    stripped = prompt.strip()
    if stripped.startswith("/"):
        return ""
    found = files_from(data, prompt)
    attachments = data.get("attachments")
    has_attachment = isinstance(attachments, list) and any(
        isinstance(item, dict) for item in attachments
    )
    if not found and not has_attachment:
        return ""
    if not found:
        return (
            "The user attached a file. A spreadsheet fits the risk skill, or the "
            "checklist skill when it is a form. A Word procedure, PDF, or BPMN fits "
            "the process skill or the qcp skill. The matching skill applies without "
            "a slash command.\n"
        )
    prompt_scores = scores(prompt + "\n" + " ".join(name for name, _kind in found))
    parts = []
    for name, kind in found[:4]:
        parts.append("%s. %s" % (label_for(name, kind), advice_for(kind, prompt_scores)))
    extra = ""
    if len(found) > 4:
        extra = " Further files use the same choice."
    return (
        "The user attached or named a file. "
        + " ".join(parts)
        + extra
        + " The matching skill applies without a slash command.\n"
    )


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        return 0
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return 0
    if not isinstance(data, dict):
        return 0
    event = data.get("hook_event_name")
    if event == "SessionStart":
        sys.stdout.write(session_text())
    elif event == "UserPromptSubmit":
        hint = route(data)
        if hint:
            sys.stdout.write(hint)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
