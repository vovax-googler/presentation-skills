#!/usr/bin/env bash
# Convert light-deck HTML decks (or their src folders) to PPTX. Installs python-pptx into ./.deps on first run.
#   ./run.sh path/to/deck.html
#   ./run.sh deck1.html deck2.html -o out/                                    # several decks
#   ./run.sh --mode image -o talk.pptx deck.html                              # pictures only
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if ! PYTHONPATH="$HERE/.deps" python3 -c "import pptx" 2>/dev/null; then
  echo "Installing python-pptx into $HERE/.deps ..."
  python3 -m pip install -q --target "$HERE/.deps" -r "$HERE/requirements.txt"
fi
if ! python3 -c "import playwright" 2>/dev/null; then
  echo "Playwright is missing: pip install --user playwright && python3 -m playwright install chromium" >&2
  exit 1
fi
exec python3 "$HERE/html2pptx.py" "$@"
