#!/bin/bash
set -euo pipefail
cd "$HOME"
runtime=/usr/lib/specroad/specroad/_installed
pys=("$runtime"/patchharbor-*.pyz)
ph=${pys[0]}
(cd "$runtime" && sha256sum --strict -c SHA256SUMS)
mkdir exchange send
python3 -ISB - "$ph" "$HOME/checkout" "$HOME/exchange" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, sys.argv[1])
from patchharbor import api
repo = Path(sys.argv[2])
api.register(repo)
api.configure_exchange_directory(Path(sys.argv[3]), repository=repo)
PY
digest() { sha256sum "$1" | cut -d' ' -f1; }
transport=(--profile ai-runtime --patchharbor-pyz "$ph" --patchharbor-pyz-sha256 "$(digest "$ph")")
specroad bundle create "${transport[@]}" --direction outbound --project "$HOME/checkout/project" \
  --specroad-pyz "$runtime/specroad.pyz" --specroad-pyz-sha256 "$(digest "$runtime/specroad.pyz")" \
  --output-root "$HOME/send" --output outbound.zip --format json > export.json
specroad bundle extract "${transport[@]}" --expected-sha256 "$(digest send/outbound.zip)" \
  --runtime-workspace "$HOME/open" --output "$HOME/received" "$HOME/send/outbound.zip"
specroad validate --strict --project "$HOME/received/project"
cmp checkout/project/specroad.json received/project/specroad.json
python3 -ISB /proof/check_installed_analyzer.py
