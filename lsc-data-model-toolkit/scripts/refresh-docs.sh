#!/usr/bin/env bash
# Re-download the Life Sciences Cloud data model guides into docs/ and rebuild INDEX.md.
# Usage: scripts/refresh-docs.sh   (run from the toolkit folder)
set -euo pipefail
cd "$(dirname "$0")/.."
base="https://developer.salesforce.com/docs"
mkdir -p docs/data-models docs/dev-guide
curl -fsSL "$base/platform/data-models/guide/life-sciences-cloud-category.md" -o docs/data-models/_category-life-sciences.md
# Slugs come from the category page links
grep -o '(/docs/platform/data-models/guide/[a-z0-9-]*\.md)' docs/data-models/_category-life-sciences.md \
  | tr -d '()' | sed 's#.*/##' | while read -r f; do
  curl -fsSL "$base/platform/data-models/guide/$f" -o "docs/data-models/$f" || echo "FAILED $f"
done
for u in lsc-data-models-overview life-sciences-clinical-engagement life-sciences-customer-engagement-data-model \
         life-sciences-patient-engagement-data-model life-sciences-medtec-commercial-engagement; do
  curl -fsSL "$base/industries/life-sciences-dev-guide/guide/$u.md" -o "docs/dev-guide/dev_$u.md" || echo "FAILED $u"
done
python3 scripts/build-index.py
echo "Refreshed $(date +%F). Update the 'Last refreshed' date in README.md."
