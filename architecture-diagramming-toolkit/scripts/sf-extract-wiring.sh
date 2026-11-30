#!/usr/bin/env bash
# Extract the deployed wiring of a Salesforce project as plain text, so low-level (C4 Level 3)
# diagrams use only names that exist in the code. Run from the SFDX project root.
#
# Usage: sf-extract-wiring.sh [prefix]     e.g.  sf-extract-wiring.sh Acme
#   prefix filters Apex classes, LWCs, flows and prompt templates by name (case-insensitive).
#
# Output sections: LWC -> Apex, prompt templates (model, retrievers, inputs, active version),
# Apex call graph for prefixed classes, flows -> invocable Apex, Apex REST resources,
# agent actions in Agent Script bundles, custom metadata records with field values.
#
# Read the custom metadata section together with the call graph: classes instantiated by name
# from metadata (Type.forName, provider/strategy registries) show no callers in the call graph.
# The call graph greps every class, so it takes a minute or two on a large org project.
set -u   # no -e/pipefail: a non-matching grep is normal in a report
P="${1:-}"
APP="force-app/main/default"
[ -d "$APP" ] || { echo "Run from the SFDX project root ($APP not found)" >&2; exit 1; }
cd "$APP"
filt() { if [ -n "$P" ]; then grep -i "$P"; else cat; fi; }

echo "== LWC -> Apex methods"
for d in $(ls lwc 2>/dev/null | filt); do
  m=$(grep -ho "@salesforce/apex/[A-Za-z0-9_.]*" lwc/$d/*.js 2>/dev/null | sed 's#@salesforce/apex/##' | sort -u | tr '\n' ' ')
  echo "$d: $m"
done

echo; echo "== Prompt templates (model | retrievers | inputs | activeVersionIdentifier present)"
for f in $(ls genAiPromptTemplates 2>/dev/null | filt); do
  x="genAiPromptTemplates/$f"
  model=$(grep -o '<primaryModel>[^<]*' "$x" | head -1 | sed 's/<primaryModel>//')
  retr=$(grep -o 'EinsteinSearch:[A-Za-z0-9_]*' "$x" | sort -u | tr '\n' ' ')
  inputs=$(grep -o '<apiName>[^<]*' "$x" | sed 's/<apiName>//' | sort -u | tr '\n' ',')
  act=$(grep -c activeVersionIdentifier "$x" || true)
  echo "${f%%.genAiPromptTemplate-meta.xml}: model=${model:-<org default>} | retr=${retr:-none} | inputs=$inputs | active=$act"
done

echo; echo "== Apex call graph (who references each class)"
for c in $(ls classes/*.cls 2>/dev/null | xargs -n1 basename | sed 's/\.cls$//' | grep -v -i test | filt); do
  refs=$(grep -lw "$c" classes/*.cls flows/*.xml triggers/*.trigger aiAuthoringBundles/*/* genAiFunctions/*/* lwc/*/*.js 2>/dev/null \
    | grep -v -i test | grep -v "/$c.cls" | xargs -n1 basename 2>/dev/null | sed 's/\.cls$//;s/-meta\.xml$//' | sort -u | tr '\n' ' ')
  head=$(grep -m1 -o "\(public\|global\)\( with sharing\| without sharing\| inherited sharing\)\?\( virtual\| abstract\)\? \(class\|interface\) [A-Za-z0-9_]*\( implements [A-Za-z0-9_, .]*\)\?" classes/$c.cls || true)
  echo "$c  [$head]  <- $refs"
done

echo; echo "== Flows -> invocable Apex"
for f in $(ls flows 2>/dev/null | filt); do
  a=$(grep -o '<actionName>[^<]*' flows/$f | sed 's/<actionName>//' | sort -u | tr '\n' ' ')
  [ -n "$a" ] && echo "${f%%.flow-meta.xml}: $a"
done

echo; echo "== Apex REST resources"
grep -l "@RestResource" classes/*.cls 2>/dev/null | filt | while read -r f; do
  echo "$(basename $f .cls): $(grep -o "urlMapping='[^']*'" $f)"
done

echo; echo "== Agent Script actions"
for b in $(ls aiAuthoringBundles 2>/dev/null | filt); do
  a=$(grep -ho "\(apex\|flow\|prompt\)://[A-Za-z0-9_]*" aiAuthoringBundles/$b/* 2>/dev/null | sort -u | tr '\n' ' ')
  echo "$b: $a"
done

echo; echo "== Custom metadata records (field=value)"
for f in $(ls customMetadata 2>/dev/null | filt); do
  python3 - "customMetadata/$f" <<'EOF'
import re, sys
x = open(sys.argv[1]).read()
d = re.findall(r'<field>(\w+)</field>\s*<value[^>]*>([^<]*)</value>', x)
print(sys.argv[1].split('/')[-1].replace('.md-meta.xml', '') + ': ' + ' | '.join('%s=%s' % kv for kv in d))
EOF
done
