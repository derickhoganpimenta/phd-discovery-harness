# Deploy — PhD Discovery Harness

Production stack for a single VPS (Docker Compose + Caddy). Minimum practical size for initial tests: **2 vCPU / 8 GB RAM / 60+ GB disk**.

## 1. Server

- Ubuntu 22.04 or 24.04 (x86_64)
- Docker Engine + Docker Compose plugin
- Ports **80** and **443** open
- Outbound HTTPS (LLM providers and external targets)
- DNS A records:

```text
app.yourdomain.com → VPS IPv4
api.yourdomain.com → VPS IPv4
```

## 2. Install Docker (Ubuntu)

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker "$USER"
```

Log out and back in so the `docker` group applies. Add ~4 GB swap on 8 GB VPS:

```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

## 3. Checkout and env

```bash
git clone git@github.com:derickhoganpimenta/phd-discovery-harness.git
cd phd-discovery-harness
git checkout feature/vps-deploy

./bin/setup-production-env yourdomain.com you@yourdomain.com
```

That writes `deploy/.env` (gitignored) with generated secrets.

Optional: add `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` in `deploy/.env` for LLM discovery.

HTTP-only first boot (no TLS, useful before DNS/Let’s Encrypt):

```bash
./bin/setup-production-env --force --http yourdomain.com
```

## 4. Start

```bash
./bin/deploy up -d --build
./bin/deploy ps
./bin/deploy logs -f --tail=100
```

`bin/deploy` is a wrapper around `docker compose --env-file deploy/.env -f docker-compose.prod.yml`.

## 5. Verify

- UI: `https://app.yourdomain.com`
- Gateway health: `https://api.yourdomain.com/health`
- Seeded logins (change immediately):

| Email | Password |
|-------|----------|
| admin@harness.local | password123 |
| researcher@harness.local | password123 |

Do not enable the observability profile on an 8 GB VPS.

## 6. Operations

```bash
./bin/deploy ps
./bin/deploy logs -f agent-worker
./bin/deploy restart gateway
./bin/deploy down
```

After git pulls:

```bash
git pull
./bin/deploy up -d --build
```

## Firewall

Allow only 22, 80, and 443. PostgreSQL, Redis, and Redpanda are not published to the host.
