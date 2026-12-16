# PhD Pilot Next.js

A controlled membership and class management **Next.js SPA** target, with the same domain as [`phd-pilot-base`](../phd-pilot-base). It is built like a real internal dashboard: React components, client-side routing, and JSON API routes.

> **This is an experimental local environment.** Do not deploy to production. Seeded credentials are intentionally predictable.

## Why it looks “linkless”

Many production SPAs do not expose crawlable `<a href>` markup:

- Authenticated screens render **only after mount** (`ClientOnly`). View Source shows a shell (`Loading application…`), not member URLs.
- Navigation uses **buttons + `router.push`**, not `<a href>`. Hovering does not show a destination in the browser status bar.
- Rows are clickable `<tr>` elements. There are no resource hyperlinks in the DOM.

The discovery harness is expected to recover operations from **`/api/*` JSON traffic** and JS bundles (`/_next/static`), not from HTML anchors. Login remains a normal HTML form so Playwright can sign in.

## Quick start

```bash
cd phd-pilot-next-js
docker compose up --build
```

Open [http://localhost:3001](http://localhost:3001)

## Seeded credentials

| Role     | Email                 | Password     |
|----------|-----------------------|--------------|
| Admin    | admin@pilot.local     | password123  |
| Operator | operator@pilot.local  | password123  |
| Member   | member1@pilot.local   | password123  |

The member account is linked to **Alice Johnson**. Data is in-memory and reseeds on restart.

## Discovery harness

Register in [`phd-discovery-harness`](../phd-discovery-harness):

| Field | Value |
|-------|--------|
| URL | `http://host.docker.internal:3001` |
| UI surface | **SPA** |
| Login email | `operator@pilot.local` (or `admin@pilot.local` for notification logs) |
| Login password | `password123` |
| Login page URL | `http://host.docker.internal:3001/session/new` |
| Context prompt | `Next.js membership and class management portal` |

Do not run `targets/spa-demo` at the same time — both use port 3001.

## Stack

- Next.js 14 App Router
- React client components
- Next.js Route Handlers at `/api/*`
- Docker (standalone production build)

## License

Research project — see repository for details.
