#!/bin/bash
# Cài bộ công cụ Node của skill build-deck, ghim đúng phiên bản, vào ngoài repo.
# Nơi cài: $QNOS_DECK_TOOLS, mặc định ~/Tools/build-deck. Chạy lại được nhiều lần.
set -euo pipefail
DIR="${QNOS_DECK_TOOLS:-$HOME/Tools/build-deck}"
command -v node >/dev/null || { echo "Thiếu node: cài Node.js trước" >&2; exit 1; }
mkdir -p "$DIR"; cd "$DIR"
[ -f package.json ] || echo '{"name":"build-deck-tools","private":true}' > package.json
npm install --save-exact --ignore-scripts --no-fund --no-audit \
  pptxgenjs@4.0.1 @resvg/resvg-js@2.6.2 @tabler/icons@3.31.0
echo "bộ công cụ ở $DIR"
