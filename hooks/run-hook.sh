#!/bin/sh
# Claude Code runs this from hooks/hooks.json. Python does the routing.
# Without Python, SessionStart still prints the static brief, and a prompt
# that names a file gets a shorter hint. POSIX sh, so Git Bash on Windows
# and /bin/sh on macOS and Linux both run it.
set -u
# Parameter expansion, not the dirname binary, so a minimal PATH still finds the files.
case $0 in
  */*) base=$0 ;;
  *) base=./$0 ;;
esac
dir=$(CDPATH= cd -- "${base%/*}" && pwd) || exit 0

if command -v python3 >/dev/null 2>&1; then
  exec python3 "$dir/bo-hook.py"
fi
if command -v python >/dev/null 2>&1; then
  exec python "$dir/bo-hook.py"
fi
if command -v py >/dev/null 2>&1; then
  exec py -3 "$dir/bo-hook.py"
fi

input=$(cat || true)
event=$(printf '%s' "$input" | sed -n 's/.*"hook_event_name"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)

case "$event" in
  SessionStart)
    cat "$dir/session-context.txt"
    company=${CLAUDE_PLUGIN_OPTION_BO_COMPANY_NAME:-}
    language=${CLAUDE_PLUGIN_OPTION_BO_LANGUAGE:-}
    if [ -n "$company" ]; then
      printf 'BO_COMPANY_NAME is %s.\n' "$company"
    fi
    if [ -n "$language" ]; then
      printf 'BO_LANGUAGE is %s.\n' "$language"
    fi
    ;;
  UserPromptSubmit)
    printf '%s' "$input" | grep -qE '\.(xlsx|xls|xlsm|csv|docx|doc|pdf|bpmn|png|jpe?g|gif|webp|txt|diagram\.json|checklist\.json|ra\.json|vocabularies\.json)|"file_path"|"media_type"' || exit 0
    printf '%s\n' "The user attached or named a file. A spreadsheet fits the risk skill, or the checklist skill when it is a form. A Word procedure, PDF, or BPMN fits the process skill or the qcp skill. The matching skill applies without a slash command."
    ;;
esac
exit 0
