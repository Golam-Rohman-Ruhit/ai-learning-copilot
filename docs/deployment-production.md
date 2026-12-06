# Production Deployment Runbook — copilotstrata.com

Public, industry-grade deployment of the AI Learning Copilot.

## Architecture

```
Internet
   │  HTTPS (Let's Encrypt, auto-renew via certbot)
   ▼
nginx (TLS termination + reverse proxy)
   ├── app.copilotstrata.com      -> student-ui   (Streamlit :8501, websockets)
   ├── teacher.copilotstrata.com  -> teacher-ui   (Streamlit :8502)
   └── api.copilotstrata.com      -> api          (FastAPI :8000, 4GB uploads)
         └── SQLite + Chroma on persistent Docker volumes
```

All services run in Docker Compose with `restart: unless-stopped`, health
checks, and nightly backups (`scripts/backup.sh`, keep 14).

## Prerequisites

1. **Domain** — registered at Name.com via the GitHub Student Pack credit:
   `copilotstrata.com`
2. **DNS at Name.com** — one A record for `@` and one for each subdomain
   pointing to the droplet IP (`app`, `teacher`, `api`)
3. **VM** — DigitalOcean droplet, Ubuntu 24.04, 4 GB RAM / 2 vCPU
   ($200 Student Pack credit; ~$24/month, ~7 months free)
4. **Firewall** on the droplet: open 22 (SSH), 80, 443 only.
   Ports 8000/8501/8502 are internal to the Docker network — never public.

## Deploy (one command from your machine)

```bash
DOMAIN=copilotstrata.com SSH_HOST=<droplet-ip> bash scripts/deploy_vm.sh
```

The script: installs Docker → clones the repo → writes a random SECRET_KEY +
teacher access code into the VM's .env → substitutes the domain in
nginx.conf → issues the first Let's Encrypt certificate → starts the stack.

## Security model (public exposure)

- **Rate limiting**: 30 req/min per IP on `/auth/login` and `/qa/ask`
  (configurable via `RATE_LIMIT_PER_MINUTE`)
- **Teacher gate**: a random `TEACHER_ACCESS_CODE` generated at deploy time is
  required for `teacher_*` logins (the UI asks for it)
- **Signing secret**: random per-deployment `SECRET_KEY` — tokens cannot be forged
- **LLM keys**: only in the VM's `.env` (chmod 600), never in the repo
- **No anonymous write paths**: upload/review/approve are all teacher-gated

## Operations

| Task | Command (on VM) |
|------|-----------------|
| Logs | `docker compose -f docker-compose.prod.yml logs -f api` |
| Update | `cd /opt/ai-learning-copilot && git pull && docker compose -f docker-compose.prod.yml up -d --build` |
| Add materials | Teacher UI → Batch import (reads `data/teacher_materials/` + open corpus) |
| Backup now | `bash scripts/backup.sh` |
| Restore | `tar -xzf state-<stamp>.tar.gz -C /` then `docker compose restart` |
| Health | `curl -sf https://api.copilotstrata.com/health` |

## Cost & lifetime

- DigitalOcean 4GB droplet: ~$24/mo against the $200 credit (~7 months)
- Domain: free for year 1 via Student Pack; ~$15/year after
- TLS: Let's Encrypt, free, auto-renewing
- LLM: pay-as-you-go DeepSeek/NVIDIA free tiers (budget: a few $/month)
