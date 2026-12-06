# Optional Integrations

## AppWrite (GitHub Student Pack)

Wired as an **optional** backend-as-a-service for future work:

- **MCP server**: `appwrite` registered in Claude Code (`claude mcp add appwrite --transport http https://mcp.appwrite.io`),
  authenticated via env vars in the local MCP config (`APPWRITE_ENDPOINT`, `APPWRITE_PROJECT_ID`, `APPWRITE_API_KEY`).
- **Config**: `appwrite.json` at the repo root (endpoint + project id — safe to commit).
- **Secret**: `APPWRITE_API_KEY` lives in the gitignored `.env`.

**Status:** not used by the core product. The capstone brief pins SQLite + local
Chroma, and the anonymous-account prototype works without an external BaaS.
Candidate future uses (explicitly future work, not claimed features):
- AppWrite Auth for real multi-user accounts in a production deployment
- AppWrite Storage as a remote bucket for teacher uploads
- AppWrite Functions for scheduled evaluation runs

## Cloud deployment (Student Pack)

DigitalOcean credit is the planned host for a public demo (see
`docs/deployment.md`); Docker packaging (`Dockerfile` + `docker-compose.yml`)
makes the full stack portable to any VM.
