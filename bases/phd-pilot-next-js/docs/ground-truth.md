# Ground Truth — PhD Pilot Next.js

> **Researcher-only document**
>
> Same domain model as `phd-pilot-base`. Do not provide this document to the discovery agent.

Ground Truth Version: 1.0  
Date: 2026-08-26  
Target: Next.js SPA (client-rendered, no crawlable resource links)

See [phd-pilot-base/docs/ground-truth.md](../../phd-pilot-base/docs/ground-truth.md) for the shared entity model.

## Target-specific notes

- UI surface: `spa_next`
- Private backend prefix: `/api`
- Login: `/login` and `/session/new`
- Authenticated DOM has no `<a href>` for domain resources
- Operator cannot list users or notification logs; admin can
