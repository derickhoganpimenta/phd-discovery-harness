# Local setup — PhD Discovery Harness

## Prerequisites

- Docker & Docker Compose
- [`phd-pilot-base`](../phd-pilot-base) running on port 3000
- Optional SPA target: [`phd-pilot-next-js`](../phd-pilot-next-js) on port 3001
- Optional applet target: [`phd-pilot-java-applet`](../phd-pilot-java-applet) on port 3002 (legacy Java applet)

## Observability (optional)

```bash
docker compose --profile observability up -d
```

| Service | URL |
|---------|-----|
| Dozzle (container logs) | http://localhost:9999 |
| Grafana | http://localhost:3000 (admin / harness-dev) |
| Prometheus | http://localhost:9090 |

Gateway exposes Prometheus metrics at `http://localhost:5001/metrics`.

Platform navbar links to Grafana when `GRAFANA_URL` is set (default `http://localhost:3000`).

## Experiment protocol

See [`docs/experiment-protocol.md`](experiment-protocol.md) for reproducible evaluation runs, discovery modes, and batch aggregation.

## External targets

See [`docs/external-targets.md`](external-targets.md) for Cloudflare staging and the spa-demo second target.

## Browser engine (Chromium vs Google Chrome)

When you **Register target**, choose **Chromium** (default) or **Google Chrome**. The same engine is used for discovery and for every generated API call. You can change it later on Edit.

| Environment | Chromium | Google Chrome |
|-------------|----------|---------------|
| Docker (default image) | Yes — always installed | No — requires rebuild |
| Mac/Linux (native Python) | Yes — via `playwright install chromium` | Yes — if Chrome is installed on the host |

**Docker with Chrome** (optional, for external/Cloudflare targets):

```bash
INSTALL_PLAYWRIGHT_CHROME=true docker compose build agent-worker gateway
docker compose up -d
```

Set **Browser engine → Google Chrome** on Register target (or Edit), or use global fallback `BROWSER_CHANNEL=chrome` in `.env`.

If Chrome is selected but not installed in the container, discovery fails with: *Google Chrome not installed in agent-worker; use Chromium or rebuild image with Chrome*.

## Agent & LLM settings

Configure provider, model, and API key at **Agent & LLM** in the navbar (`/settings/agent`). Target-specific overrides are available on target registration/edit forms.

## Quick start

```bash
# Terminal 1 — target system
cd ../phd-pilot-base
docker compose up

# Terminal 2 — harness platform
cd phd-discovery-harness
cp .env.example .env
docker compose up --build
```

Open **http://app.localhost:8080** (Caddy maps port 8080 → services).

Default users (after seed):

| Email | Password |
|-------|----------|
| admin@harness.local | password123 |
| researcher@harness.local | password123 |

## Register phd-pilot-base as target

1. Sign in at http://app.localhost:8080
2. Register target with URL: `http://host.docker.internal:3000`
3. **Target login (optional)** — only if the portal requires sign-in:
   - Login email: `operator@pilot.local`
   - Login password: `password123`
   - Login page URL: `http://host.docker.internal:3000/session/new`
4. Context prompt: "Membership and class management portal"
5. Start discovery

When ready:

- Swagger: http://api.localhost:8080/{slug}/docs
- OpenAPI JSON: http://api.localhost:8080/{slug}/openapi.json
- Postman collection: download from the target page, or open http://api.localhost:8080/{slug}/postman.json (import into Postman)

### Calling the generated API

Authentication is a two-step flow. Credentials belong to the **target system**, not the Harness platform.

```bash
# 1. Create a target session (use any valid user on the target portal)
curl -X POST http://api.localhost:8080/{slug}/v1/session \
  -H "Content-Type: application/json" \
  -d '{"email":"operator@pilot.local","password":"password123"}'

# Response: {"token":"{slug}:operator@pilot.local","type":"target_session"}

# 2. Call data endpoints with the session token
curl http://api.localhost:8080/{slug}/v1/members \
  -H "Authorization: Bearer {slug}:operator@pilot.local"
```

For **restricted** targets, also send the platform API key:

```bash
-H "X-Platform-Api-Key: your-platform-key"
```

The login fields on target registration are used only during **discovery** (so the agent can explore the portal). API consumers authenticate with their own target credentials via `/v1/session`.

- API: http://api.localhost:8080/{slug}/v1/members

## Evaluate (researcher)

```bash
docker compose exec platform bin/rails harness:evaluate[your-slug]
```

Ground truth is **not** fed to the discovery agent — evaluation uses the built-in benchmark operation set aligned with `phd-pilot-base/docs/ground-truth.md`.

## Generated API smoke

Local stack (ready targets):

```bash
docker compose exec platform bin/rails harness:smoke
# or one slug: docker compose exec platform bin/rails harness:smoke[pilot-next-js]
```

CI runs the same CRUD checks against `targets/smoke-pilot` on Chromium and Google Chrome:

```bash
docker compose -f docker-compose.ci.yml up -d --build
docker compose -f docker-compose.ci.yml exec platform bin/rails harness:seed_smoke
docker compose -f docker-compose.ci.yml exec platform bin/rails harness:smoke[smoke-pilot]
```

## Run tests (Docker)

With the stack running (`docker compose up -d`):

```bash
# All tests (gateway + platform)
./bin/test

# Gateway only (pytest, 32 tests)
./bin/test gateway

# Platform only (Minitest + system tests)
./bin/test platform
```

Or inside each container:

```bash
docker compose exec gateway bin/test
docker compose exec platform bin/test
```

Platform tests use a **separate database** (`harness_test`) — they do not touch `harness_development`.

Discovery logs on the target page update in **real time via ActionCable** (WebSocket at `/cable`). The agent publishes `discovery.progress` events to Kafka; the platform consumer broadcasts them to the browser.

**API access logs** (on the target page, under Generated API) stream live via the same mechanism: the gateway publishes `api.access` events to Kafka; the platform buffers the last ~200 requests in Redis (1 hour retention) and pushes new entries over ActionCable.

## External targets (HTTPS on the public internet)

The discovery **agent runs inside Docker** and must reach the target URL outbound. Local targets use `host.docker.internal` and work without public internet. External hosts (e.g. `https://admin.example.com`) require containers to have working outbound HTTPS.

**Test connectivity from the agent container:**

```bash
# After rebuilding agent-worker (includes curl):
docker compose exec agent-worker curl -I --max-time 10 https://admin.daps.us/

# Without curl (works today):
docker compose exec agent-worker python -c "
import socket
host = 'admin.daps.us'
addr = socket.getaddrinfo(host, 443, socket.AF_INET)[0][4]
s = socket.create_connection(addr, timeout=10)
print('OK', addr)
s.close()
"
```

If the command works on your **Mac/host** but **fails or times out in the container**, Docker outbound traffic is blocked or misrouted. Common on **Docker Desktop for Mac**:

| Test | Host | Container | Meaning |
|------|------|-----------|---------|
| `curl -I https://admin.daps.us/` | OK | timeout | Host may use **IPv6**; Docker often has **IPv4-only** |
| `curl -4 -I https://admin.daps.us/` | timeout | timeout | IPv4 to Cloudflare blocked from both (VPN/firewall) |
| `curl -6 -I https://admin.daps.us/` | OK | fails | Enable IPv6 for Docker, or fix IPv4 routing |

**Things to try (Mac):**

1. **VPN** — disconnect or enable split tunneling so Docker Desktop / `com.docker.backend` can reach the internet.
2. **Docker Desktop → Settings → Resources → Network** — reset network; restart Docker after changes.
3. **IPv4 path** — if host `curl -4` also times out, the issue is not Docker-specific; fix VPN/firewall first.
4. **Staging / non-Cloudflare URL** — use an internal or staging host reachable over IPv4 from Docker while debugging.

Fix network access before retrying discovery — the harness will report unreachable external hosts as a blocked run with remediation steps.

External sites behind **Cloudflare or bot protection** may still fail even when TCP works; allowlist the discovery worker or use a staging environment.

## Reset target data

```bash
cd ../phd-pilot-base
docker compose exec web bin/rails db:seed
```
