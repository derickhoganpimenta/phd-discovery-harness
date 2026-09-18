# PhD Discovery Harness

Multi-tenant platform for **autonomous API discovery** from authorized web systems.

Pipeline: **browser agent → operational model → OpenAPI → executable API** exposed at `api.<domain>/{slug}/v1/...`.

## Stack

| Service | Tech |
|---------|------|
| Platform UI | Rails 8, PostgreSQL, Tailwind CSS |
| Agent worker | Python, Playwright, LiteLLM, Kafka |
| API gateway | FastAPI, Redis, Playwright |
| Infra | PostgreSQL, Redis, Redpanda, Caddy |
| Observability (optional) | Grafana, Loki, Prometheus, Dozzle |

DSR v2 features: pagination discovery/runtime, target forward headers, agent/LLM web settings, UI adapters (Rails/SPA/legacy), Grafana observability profile.

## Quick start

See [docs/local-setup.md](docs/local-setup.md).

```bash
cp .env.example .env
docker compose up --build
```

- Platform: http://app.localhost:8080
- API gateway: http://api.localhost:8080/{slug}/v1/...

## Deploy (VPS)

See [docs/deploy.md](docs/deploy.md).

```bash
./bin/setup-production-env yourdomain.com you@yourdomain.com
./bin/deploy up -d --build
```

## Target system

This harness discovers APIs from **[phd-pilot-base](../phd-pilot-base)** (or any authorized web portal). The target must **not** expose a domain API — discovery is UI-only.

## Features

- User authentication (email/password)
- Target registration (globally unique URL)
- Encrypted target credentials + agent context prompt
- Async discovery via Kafka
- Access block reports with IT remediation instructions
- Custom API domain + DNS verification
- Swagger per slug
- Researcher evaluation metrics (`bin/rails harness:evaluate[slug]`)

## License

PhD research project.
