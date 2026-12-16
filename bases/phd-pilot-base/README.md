# PhD Pilot Base

A controlled membership and class management web application used as a **target system** for PhD research on autonomous API generation from authorized web systems using AI-driven agents.

> **This is an experimental local environment.** Do not deploy to production. Seeded credentials are intentionally predictable for controlled experiments.

## Quick Start

```bash
git clone <repository-url>
cd phd-pilot-base
cp .env.example .env
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000)

## Seeded Credentials

| Role     | Email                 | Password     |
|----------|-----------------------|--------------|
| Admin    | admin@pilot.local     | password123  |
| Operator | operator@pilot.local  | password123  |
| Member   | member1@pilot.local   | password123  |

The member account is linked to **Alice Johnson**.

## Docker Commands

```bash
# Start the application
docker compose up --build

# Stop containers
docker compose down

# Reset environment (reproducible experiment)
docker compose down -v
docker compose up --build -d
docker compose exec web bin/rails db:prepare
docker compose exec web bin/rails db:seed

# Run tests
docker compose exec web bash -c "npm run build:css && bundle exec rspec"

# Development with CSS watch (requires foreman)
docker compose exec web bin/dev

# Rails console
docker compose exec web bin/rails console
```

## Application Overview

This portal provides:

- Authentication with three roles (admin, operator, member)
- Member management with search
- Membership plans and state transitions (suspend, reactivate, cancel)
- Class sessions with enrollment and cancellation
- Notification logs as observable side effects (no real email/SMS)

There is **no official domain API**. The system is designed to be explored through its web interface.

## Discovery Harness (Phase 2)

The sibling repo **[phd-discovery-harness](../phd-discovery-harness)** registers this portal as a target, runs browser-based API discovery, and exposes a generated API at `http://api.localhost:8080/{slug}/v1/...`.

1. Start this app: `docker compose up`
2. Start the harness: see [phd-discovery-harness/docs/local-setup.md](../phd-discovery-harness/docs/local-setup.md)
3. Register target URL: `http://host.docker.internal:3000` with operator credentials above

## Rate Limiting

The portal applies request rate limits (via [Rack::Attack](https://github.com/rack/rack-attack)) similar to a production web application:

| Limit | Scope | Threshold |
|-------|-------|-----------|
| Sign-in attempts | IP | 5 per 20 seconds |
| Sign-in attempts | Email | 10 per hour |
| Write requests (POST/PATCH/DELETE) | IP | 30 per minute |
| Member search | IP | 30 per minute |
| General browsing | IP | 300 per 5 minutes |

When exceeded, the server responds with **HTTP 429** and a `Retry-After` header. Repeated failed sign-ins redirect back to the login page with an error message.

Rate limiting is **disabled in the test environment** by default. The health check endpoint (`/up`) is always exempt.

## Documentation

| File | Audience | Purpose |
|------|----------|---------|
| [README.md](README.md) | Everyone | How to run the system |
| [HARNESS.md](HARNESS.md) | Researchers | Experimental environment and evaluation |
| [docs/ground-truth.md](docs/ground-truth.md) | Researchers only | Authoritative domain model (not for AI agents) |
| [PROMPT.md](PROMPT.md) | Implementers | Implementation specification |

## Technology Stack

- Ruby 3.3.7 / Rails 8.1
- PostgreSQL 16
- Docker & Docker Compose
- Server-rendered HTML with Hotwire/Turbo, Bootstrap 5, Stimulus, Import Maps, and Propshaft
- RSpec

## Development Notes

- Development uses `Dockerfile.dev` and `docker-compose.yml`
- Production deployment uses the standard `Dockerfile` with Kamal
- Seeds are idempotent — running `db:seed` resets and recreates the dataset

## License

Research project — see repository for details.
