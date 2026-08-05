# Git workflow — VitaCoach

This repo currently starts from an empty `main` branch (no commits / no remote yet).
Follow **First publish** once, then use **Daily updates** for every change.

## Safety rules

- Never commit `.env`, API keys, or `infra/k8s/secrets.yaml`
- Never force-push `main` unless the team explicitly agrees
- Prefer small PRs with a clear summary and test plan
- Keep `.env.example` updated when you add new env vars

## First publish (one-time)

### 1. Confirm secrets are ignored

```bash
cd /Users/designdev/Projects/health-ai-assistant
git check-ignore -v .env
# should print a .gitignore rule
```

### 2. Create the first commit

```bash
git add .
git status   # review: .env must NOT appear

git commit -m "$(cat <<'EOF'
Initial commit: VitaCoach health AI assistant monorepo.

Add FastAPI API, Next.js web app, Docker Compose stack, and project docs.
EOF
)"
```

### 3. Create a GitHub repo and push

```bash
# Option A: GitHub CLI
gh repo create vitacoach-health-ai-assistant --private --source=. --remote=origin --push

# Option B: manual remote
# 1) Create an empty repo on GitHub (no README)
# 2) Then:
git remote add origin git@github.com:<YOUR_ORG_OR_USER>/vitacoach-health-ai-assistant.git
git branch -M main
git push -u origin main
```

## Daily updates (feature branch + PR)

```bash
cd /Users/designdev/Projects/health-ai-assistant
git checkout main
git pull origin main

git checkout -b feat/short-description

# ... make changes ...

git status
git diff
git add <files>
git commit -m "$(cat <<'EOF'
Explain why this change exists in 1–2 sentences.
EOF
)"

git push -u origin HEAD

gh pr create --title "Short PR title" --body "$(cat <<'EOF'
## Summary
- What changed
- Why it matters

## Test plan
- [ ] Login works (`demo@vitacoach.app`)
- [ ] Dashboard loads
- [ ] Chat / meals / tracking smoke-tested
EOF
)"
```

After review:

```bash
gh pr merge --squash
git checkout main
git pull origin main
```

## Useful checks before commit

```bash
# Show what would be committed
git status
git diff --staged

# Ensure no secrets staged
git diff --staged | rg -n "gsk_|sk-|API_KEY=|SECRET=" || true

# Optional quality checks
cd apps/web && npm run lint && npm test
cd ../api && . .venv/bin/activate && pytest -q
```

## Branch naming

| Prefix | Use |
|--------|-----|
| `feat/` | New feature |
| `fix/` | Bug fix |
| `docs/` | Documentation only |
| `chore/` | Tooling, deps, cleanup |
| `refactor/` | Internal cleanup, no behavior change |

## Commit message style

- Prefer why over what
- Examples:
  - `fix login CORS by proxying API through Next.js`
  - `Add Groq LLM support with vision meal recognition`
  - `Document local Docker ports and demo credentials`

## What not to commit

| Path | Reason |
|------|--------|
| `.env` | Secrets |
| `apps/web/.next/` | Build output |
| `apps/web/node_modules/` | Dependencies |
| `apps/api/.venv/` | Virtualenv |
| `.cursor/` | Local IDE state |
| `infra/k8s/secrets.yaml` | Production secrets |

## Recovering from a bad local commit (before push)

```bash
# Undo last commit, keep files staged
git reset --soft HEAD~1

# Undo last commit, keep files unstaged
git reset HEAD~1
```

Do not rewrite history that is already pushed to `main`.
