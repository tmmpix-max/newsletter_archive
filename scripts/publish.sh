#!/usr/bin/env bash
# Run in a fresh checkout of main. Only issues.json can be published.
set -euo pipefail
cd "$(dirname "$0")/.."
test -z "$(git status --porcelain --untracked-files=no)"
test "$(git rev-parse HEAD)" = "$(git ls-remote origin refs/heads/main | cut -f1)"
tmp=$(mktemp -d)
python3 -m pip install -q --target "$tmp/lib" beautifulsoup4==4.15.0
PYTHONPATH="$tmp/lib" python3 scripts/sync.py
python3 scripts/build_site.py issues.json "$tmp/site"
if ! git diff --quiet -- issues.json; then
  git commit -m 'Archive newly sent photography newsletters' -- issues.json
  git push origin HEAD:main
else
  echo 'No new issues.'
fi
# Retry deployment even after a previous run pushed but failed to deploy.
if [[ "${1:-}" != --sync-only ]]; then
  gh workflow run publish-newsletter.yml --ref main
fi
