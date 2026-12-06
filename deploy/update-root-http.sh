#!/usr/bin/env bash
set -euo pipefail
cd /opt/Build-AI
test "$(id -u)" = 0
test -s /etc/build-studio-root.env
.venv/bin/python -m unittest -q
install -m 0644 deploy/studio-root-http.service /etc/systemd/system/build-ai.service
systemctl daemon-reload
systemctl restart build-ai
for attempt in {1..20}; do
  # The protected endpoint must challenge anonymous clients.
  if [[ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/api/health || true)" == 401 ]]; then
    systemctl is-active build-ai
    exit 0
  fi
  sleep 1
done
echo "El servicio no respondió con el acceso privado esperado." >&2
exit 1
