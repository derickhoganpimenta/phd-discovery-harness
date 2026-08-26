# External targets — Cloudflare & SPA validity (Phase 7)

## Authorized Cloudflare staging

For targets behind Cloudflare on authorized staging:

1. On Register target, choose **Google Chrome** (better bot tolerance than headless Chromium)
2. Add forward headers from IT team (e.g. `CF-Access-Client-Id`, `CF-Access-Client-Secret`, or custom allowlist token)
3. Document allowlisted egress IP for harness host

Configure forward headers on target registration (JSON array of `{name, value}`).

The agent classifies blocks via `services/agent/agent/network.py` and produces remediation reports.

## Second target (SPA / Next.js)

**Full sibling target:** [`phd-pilot-next-js`](../../phd-pilot-next-js) — same membership/class domain as `phd-pilot-base`, Next.js App Router + `/api` route handlers, Docker on port 3001. Authenticated screens omit `<a href>` (client-only render + button navigation) so discovery must use network/JS-bundle inference.

```bash
cd ../phd-pilot-next-js
docker compose up --build
```

Register in harness:

- URL: `http://host.docker.internal:3001`
- UI surface: **SPA**
- Login: `operator@pilot.local` / `password123`
- Login page: `http://host.docker.internal:3001/session/new`

Minimal in-repo stub: `targets/spa-demo/` also uses port 3001. Do not run both at once.

## Removing pilot catalog dependency

For external targets, set discovery mode to **agent**. Inference uses `_operations_from_observations()` instead of full `OPERATIONS` catalog when mode is `agent`.

Scripted/heuristic modes still use catalog as structural fallback — document this limitation in publications.

## Comparison protocol

Run evaluation on both pilot-base and spa-demo with identical N, discovery modes, and exploration levels. Compare Operation F1 and Transition F1 in evaluation reports UI.

## Next.js / SPA targets

- Set **UI surface hint → SPA**
- Discovery uses **network-first** inference: captures XHR/fetch JSON (`/api/*`, `/_next/data/*`) and scans JS bundles for API paths
- Gateway replays captured API patterns via `networkDiscovery` metadata in the runtime manifest
- Demo: `cd ../phd-pilot-next-js && docker compose up --build` → port 3001

## Java Applet / legacy embedded

Playwright **cannot** automate inside native Java applets (they render outside the DOM). Strategy:

1. Detect `<applet>` / `<object>` tags and **CheerpJ** (Java-in-WASM) runtimes
2. **Capture JSON HTTP traffic** while the page loads — applets typically call REST/SOAP backends
3. Synthesize OpenAPI from captured APIs (`networkDiscovery` on each operation)
4. **CheerpJ**: when detected, also scrape the HTML5 canvas wrapper like a normal SPA

**Full sibling target:** [`phd-pilot-java-applet`](../../phd-pilot-java-applet) — same membership/class domain as `phd-pilot-base`, Java 8 applet + `/api` backend, Docker on port 3002.

```bash
cd ../phd-pilot-java-applet
docker compose up --build
```

Register in harness:

- URL: `http://host.docker.internal:3002`
- UI surface: **Legacy embedded**
- Login: `operator@pilot.local` / `password123`
- Login page: `http://host.docker.internal:3002/session/new`

Minimal in-repo stub: `cd targets/applet-demo && npm run dev` → also port 3002 (`/api/legacy/members.json`). Do not run both on 3002 at once.

Native applets with no HTTP surface require CheerpJ migration, Java Access Bridge (desktop tier), or manual API documentation.
