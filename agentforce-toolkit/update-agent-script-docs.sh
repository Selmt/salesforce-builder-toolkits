#!/usr/bin/env zsh
# Refreshes agent-script-docs/ from the official download (updated weekly, Thursday evening PST)
# and prints which files changed. ~/.cursor/docs/agent-script keeps pointing at the new copy.
set -euo pipefail

URL="https://resources.docs.salesforce.com/rel1/doc/en-us/static/misc/AgentScriptDocs.zip"
HERE="${0:A:h}"
DOCS="$HERE/agent-script-docs"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

curl -sSfL -o "$TMP/AgentScriptDocs.zip" "$URL"
mkdir "$TMP/new"
unzip -q "$TMP/AgentScriptDocs.zip" -d "$TMP/new"
stamp="$(sed -n 's/^Last updated: //p' "$TMP/new/README.txt")"
echo "Downloaded bundle: last updated $stamp"

changes="$(diff -rq "$DOCS" "$TMP/new" | grep -v 'AgentScriptDocs-.*\.zip' || true)"
if [[ -z "$changes" ]]; then
    echo "No changes: agent-script-docs/ is already current."
    exit 0
fi
echo "$changes"

# The bundle writes "Sept"; BSD date only parses three-letter month names.
day="$(date -j -f '%b %d, %Y' "${stamp/Sept /Sep }" +%Y-%m-%d 2>/dev/null || date +%Y-%m-%d)"
cp "$TMP/AgentScriptDocs.zip" "$TMP/new/AgentScriptDocs-$day.zip"
rm -rf "$DOCS"
mv "$TMP/new" "$DOCS"
echo "Updated agent-script-docs/. Review the changes, then commit Toolkits."
