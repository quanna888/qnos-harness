#!/bin/zsh
# Dựng lại venv cho track-signals (venv KHÔNG commit — gitignore). Secret ở ~/.config/qnos/track-signals/.
cd "$(dirname "$0")/.."   # venv sống ở gốc thư mục skill, không trong scripts/
python3 -m venv .venv
.venv/bin/pip install -q google-auth google-auth-oauthlib google-api-python-client pyyaml
echo "✓ venv track-signals sẵn sàng"
