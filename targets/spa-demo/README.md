# SPA Demo Target (Phase 7)

Minimal Next.js App Router target for external validity experiments.

## Pages

- `/` — landing
- `/members` — member list (table)
- `/members/new` — create form

## Run locally

```bash
npm install
npm run dev
# http://localhost:3001
```

Register in harness with UI surface **SPA** and URL `http://host.docker.internal:3001`.

## Note

This is a lightweight static HTML/JS demo (no Next.js build required) for CI-friendly external validity. Replace with full Next.js stack when deploying Phase 7 production experiments.
