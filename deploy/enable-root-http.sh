#!/usr/bin/env bash
set -euo pipefail
umask 077
cd /opt/Build-AI
if [[ "$EUID" != 0 ]]; then echo "Ejecuta como root."; exit 1; fi
if [[ "${1:-}" != "--accept-insecure-http" ]]; then
  echo "HTTP transmite la contraseña sin cifrar. Para aceptar conscientemente: bash deploy/enable-root-http.sh --accept-insecure-http"
  exit 1
fi
export HOME=/root
export CODEX_HOME=/root/.codex
export PATH="/root/.local/bin:/usr/local/bin:/usr/bin:/bin"
codex=/root/.local/bin/codex
test -x "$codex" && test -d "$CODEX_HOME" || { echo "No se encontró la instalación de Codex de root."; exit 1; }
"$codex" login status
test -x .venv/bin/python
.venv/bin/python -m unittest -v
envfile=/etc/build-studio-root.env
if [[ ! -f "$envfile" ]]; then
  password=$(.venv/bin/python -c 'import secrets; print(secrets.token_hex(24))')
  printf 'BUILD_STUDIO_PASSWORD=%s\nBUILD_STUDIO_CODEX=%s\n' "$password" "$codex" > "$envfile"
fi
chmod 600 "$envfile"
if [[ -f /etc/systemd/system/build-ai.service && ! -f /etc/systemd/system/build-ai.service.pre-root-http ]]; then
  cp -a /etc/systemd/system/build-ai.service /etc/systemd/system/build-ai.service.pre-root-http
fi
install -m 0644 deploy/studio-root-http.service /etc/systemd/system/build-ai.service
systemctl daemon-reload
systemctl enable build-ai
systemctl restart build-ai
systemctl is-active build-ai
echo "Usuario web: studio"
echo "Contraseña web (no compartir):"
sed -n 's/^BUILD_STUDIO_PASSWORD=//p' "$envfile"
echo "URL: http://IP_DE_TU_VPS:8765"
echo "HTTP no cifra la contraseña. Usa exclusivamente para pruebas personales."
