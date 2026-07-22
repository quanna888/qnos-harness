#!/usr/bin/env bash
# Wrapper for Microsoft MarkItDown — convert file to Markdown.
#
# Usage:
#   ./convert.sh <input-file> [output-file]
#   ./convert.sh <input-file>           # → stdout
#   ./convert.sh <input-file> out.md    # → write file
#   ./convert.sh <input-file> -         # → stdout (explicit)
#
# Supported inputs: PDF, DOCX, PPTX, XLSX, HTML, CSV, JSON, XML, EPUB, ZIP,
# images (OCR), audio (needs ffmpeg), YouTube URLs.

set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_BIN="$SKILL_DIR/.venv/bin"

if [[ ! -x "$VENV_BIN/markitdown" ]]; then
  echo "[markitdown] venv not found at $VENV_BIN — re-install:" >&2
  echo "  /opt/homebrew/bin/python3.13 -m venv \"$SKILL_DIR/.venv\"" >&2
  echo "  \"$SKILL_DIR/.venv/bin/pip\" install 'markitdown[all]'" >&2
  exit 1
fi

if [[ $# -lt 1 ]]; then
  echo "Usage: $(basename "$0") <input-file> [output-file]" >&2
  exit 2
fi

INPUT="$1"
OUTPUT="${2:--}"

if [[ ! -f "$INPUT" && ! "$INPUT" =~ ^https?:// ]]; then
  echo "[markitdown] input not found: $INPUT" >&2
  exit 3
fi

if [[ "$OUTPUT" == "-" ]]; then
  "$VENV_BIN/markitdown" "$INPUT" 2>/dev/null
else
  "$VENV_BIN/markitdown" "$INPUT" -o "$OUTPUT" 2>/dev/null
  echo "[markitdown] wrote: $OUTPUT" >&2
fi
