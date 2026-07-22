#!/bin/zsh
# Dựng lại venv cho markitdown (venv KHÔNG commit — gitignore).
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q 'markitdown==0.1.6'
echo "✓ venv markitdown sẵn sàng"
