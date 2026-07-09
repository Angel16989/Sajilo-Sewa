# Branching Strategy

## Overview

```
develop  ──►  test  ──►  prod  ──►  main
  │             │           │          │
  │          (verify)   (stable)   (docs only)
  │
(daily work / dumps)
```

**Nothing goes to `main` until it has passed through all three stages.**

---

## The Four Branches

### `main`
- Documentation and project skeleton **only**
- No feature code lives here until it has been fully verified in `prod`
- Treat it as the public face of the repo — always clean, always readable
- Protected: never push directly to `main`

### `develop`
- The **dump** branch — where all active work happens
- Commit early, commit often; rough edges are fine here
- Push your daily work here without worrying about breaking things
- No code review required to push to `develop`

### `test`
- Merge from `develop` when a feature or fix is ready to verify
- Run the app here and confirm everything works end-to-end
- Fix bugs here, not in `develop`, so `test` stays ahead

### `prod`
- Merge from `test` once a feature is confirmed working
- Represents what is (or will be) deployed to production
- Should always be in a runnable, stable state

---

## Workflow

```
1. Write code on  develop
2. Merge develop → test     (smoke-test the whole app)
3. Merge test    → prod     (confirm stable, ready to deploy)
4. Merge prod    → main     (only docs + finalized code reach here)
```

### Day-to-day example

```bash
# Work on develop
git checkout develop
# ... make changes ...
git add . && git commit -m "feat: improve search results"
git push origin develop

# Ready to test?
git checkout test
git merge develop
git push origin test
# → run the app, check everything works

# Verified? Promote to prod
git checkout prod
git merge test
git push origin prod

# Stable release? Land it in main
git checkout main
git merge prod
git push origin main
```

---

## Commit Message Convention

Use a short prefix so the log is easy to scan:

| Prefix | When to use |
|--------|-------------|
| `feat:` | New feature or page |
| `fix:` | Bug fix |
| `docs:` | Documentation only |
| `style:` | UI/CSS changes |
| `refactor:` | Code cleanup, no behaviour change |
| `chore:` | Deps, config, tooling |

---

## What lives where

| Branch | Python code | HTML templates | Docs | Docker |
|--------|-------------|----------------|------|--------|
| `main` | — | — | ✅ | ✅ skeleton |
| `develop` | ✅ | ✅ | ✅ | ✅ |
| `test` | ✅ | ✅ | ✅ | ✅ |
| `prod` | ✅ | ✅ | ✅ | ✅ |
