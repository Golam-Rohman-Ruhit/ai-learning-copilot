#!/usr/bin/env bash
# One-shot production deployment to a fresh Ubuntu VM.
#
# Usage (from your machine):
#   DOMAIN=golamrohmanruhit.tech SSH_HOST=<droplet-ip> bash scripts/deploy_vm.sh
#
# Steps: docker install -> repo clone -> prod env -> nginx domain fill ->
# initial cert issuance -> compose up -> seed check.
set -euo pipefail

DOMAIN="${DOMAIN:?set DOMAIN, e.g. golamrohmanruhit.tech}"
SSH_HOST="${SSH_HOST:?set SSH_HOST to the droplet IP}"
SSH_USER="${SSH_USER:-root}"
REPO_URL="${REPO_URL:-https://github.com/Golam-Rohman-Ruhit/ai-learning-copilot.git}"

ssh() { command ssh -o StrictHostKeyChecking=accept-new "$SSH_USER@$SSH_HOST" "$@"; }

echo "==> Installing Docker on the VM"
ssh 'bash -s' <<'REMOTE'
set -e
if ! command -v docker >/dev/null; then
    apt-get update -y && apt-get install -y ca-certificates curl
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" > /etc/apt/sources.list.d/docker.list
    apt-get update -y && apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
fi
systemctl enable --now docker
REMOTE

echo "==> Cloning the repository"
ssh "test -d /opt/ai-learning-copilot || git clone $REPO_URL /opt/ai-learning-copilot"

echo "==> Writing production environment (on the VM)"
ssh 'bash -s' <<REMOTE
cd /opt/ai-learning-copilot
git pull --ff-only origin main || true
SECRET_KEY="\$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
ACCESS_CODE="\$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')"
cat > .env <<EOF
SECRET_KEY=\$SECRET_KEY
TEACHER_ACCESS_CODE=\$ACCESS_CODE
RATE_LIMIT_PER_MINUTE=30
DASHSCOPE_API_KEY=
DEEPSEEK_API_KEY=${DEEPSEEK_API_KEY:-}
NVIDIA_API_KEY=${NVIDIA_API_KEY:-}
GEMINI_API_KEY=${GEMINI_API_KEY:-}
EOF
# nginx domain substitution
sed -i "s/__DOMAIN__/$DOMAIN/g" nginx/nginx.conf
chmod 600 .env
REMOTE

echo "==> First-run TLS certificate issuance"
ssh "cd /opt/ai-learning-copilot && docker compose -f docker-compose.prod.yml up -d --build"
sleep 45
ssh "cd /opt/ai-learning-copilot && docker compose -f docker-compose.prod.yml run --rm certbot certonly --webroot -w /var/www/certbot -d $DOMAIN -d app.$DOMAIN -d teacher.$DOMAIN -d api.$DOMAIN --email admin@$DOMAIN --agree-tos --no-eff-email"
ssh "cd /opt/ai-learning-copilot && docker compose -f docker-compose.prod.yml restart nginx"

echo "==> Deployment complete."
echo "    Student: https://app.$DOMAIN   Teacher: https://teacher.$DOMAIN   API: https://api.$DOMAIN/docs"
echo "    Teacher access code: run 'ssh $SSH_USER@$SSH_HOST grep TEACHER_ACCESS_CODE /opt/ai-learning-copilot/.env'"
