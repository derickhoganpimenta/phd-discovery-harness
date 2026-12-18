#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 --apply <run-token> [http-port] [db-port]" >&2
  echo "Creates a fresh, isolated phd-pilot-base Compose project." >&2
}

if [[ "${1:-}" != "--apply" || $# -lt 2 || $# -gt 4 ]]; then
  usage
  exit 2
fi

run_token="$2"
http_port="${3:-3001}"
db_port="${4:-5433}"
if [[ ! "$run_token" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,48}$ ]]; then
  echo "Refusing unsafe run token: $run_token" >&2
  exit 2
fi
for port in "$http_port" "$db_port"; do
  if [[ ! "$port" =~ ^[0-9]{1,5}$ ]] || (( port < 1024 || port > 65535 )); then
    echo "Refusing invalid host port: $port" >&2
    exit 2
  fi
done
if [[ "$http_port" == "$db_port" ]]; then
  echo "HTTP and database ports must differ." >&2
  exit 2
fi

repo_root="$(git rev-parse --show-toplevel)"
compose_file="$repo_root/bases/phd-pilot-base/docker-compose.yml"
output_dir="$repo_root/research/studies/sasi-cmomgen-demonstration-v1/runs/$run_token"
output_file="$output_dir/reset.json"
project_name="sasi-demo-target-$run_token"
if [[ ! -f "$compose_file" ]]; then
  echo "Target Compose file not found: $compose_file" >&2
  exit 2
fi
if [[ -e "$output_file" ]]; then
  echo "Reset record already exists; refusing to overwrite: $output_file" >&2
  exit 2
fi
if [[ -n "$(git -C "$repo_root" status --porcelain --untracked-files=all -- bases/phd-pilot-base)" ]]; then
  echo "Target source has local changes; refusing a reproducibility run." >&2
  exit 2
fi

for port in "$http_port" "$db_port"; do
  if nc -z 127.0.0.1 "$port" >/dev/null 2>&1; then
    echo "Host port $port is occupied; refusing to start the isolated target." >&2
    exit 3
  fi
done

target_commit="$(git -C "$repo_root" rev-parse HEAD)"
target_tree="$(git -C "$repo_root" rev-parse 'HEAD:bases/phd-pilot-base')"
compose_sha256="$(shasum -a 256 "$compose_file" | awk '{print $1}')"
override_file="$(mktemp "${TMPDIR:-/tmp}/sasi-demo-compose.XXXXXX.yml")"
trap 'rm -f "$override_file"' EXIT
cat > "$override_file" <<EOF
services:
  db:
    ports: !override
      - "127.0.0.1:${db_port}:5432"
  web:
    ports: !override
      - "127.0.0.1:${http_port}:3000"
    volumes:
      - target: /rails/tmp/pids
        type: volume
        source: demo_pids
volumes:
  demo_pids:
EOF

compose=(docker compose --env-file /dev/null --project-name "$project_name" --file "$compose_file" --file "$override_file")
if [[ -n "$("${compose[@]}" ps --quiet)" ]]; then
  echo "Compose project already exists; refusing to reuse its state: $project_name" >&2
  exit 3
fi

export DATABASE_USER=postgres DATABASE_PASSWORD=postgres DATABASE_NAME=phd_pilot_base_development
echo "Starting fresh isolated target project '$project_name' on localhost:$http_port."
"${compose[@]}" up --build --detach

ready=0
for attempt in $(seq 1 90); do
  if curl --fail --silent "http://127.0.0.1:$http_port/up" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" -ne 1 ]]; then
  echo "Target did not become healthy at http://127.0.0.1:$http_port/up." >&2
  "${compose[@]}" logs --no-color --tail=120 >&2 || true
  exit 4
fi

# The target seed file clears and recreates all records. This project has its own DB volume.
"${compose[@]}" exec --no-TTY web bin/rails db:seed
seed_state="$("${compose[@]}" exec --no-TTY web bin/rails runner '
  require "json"
  require "digest"
  classes = %w[User Member MembershipPlan Membership ClassSession Enrollment NotificationLog]
  state = classes.to_h do |name|
    model = name.safe_constantize
    abort "Missing seeded model: #{name}" unless model
    excluded = %w[created_at updated_at]
    excluded << "password_digest" if name == "User"
    rows = model.order(:id).map { |record| record.attributes.except(*excluded).sort.to_h }
    [name, {count: rows.length, sha256: Digest::SHA256.hexdigest(JSON.generate(rows))}]
  end
  puts JSON.generate(state)
')"

mkdir -p "$output_dir"
python3 - "$output_file" "$run_token" "$project_name" "$http_port" "$db_port" "$target_commit" "$target_tree" "$compose_sha256" "$seed_state" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

path, run_token, project, http_port, db_port, commit, tree, compose_sha256, seed_state = sys.argv[1:]
record = {
    "run_token": run_token,
    "compose_project": project,
    "target_url": f"http://127.0.0.1:{http_port}",
    "http_port": int(http_port),
    "db_port": int(db_port),
    "reset_at_utc": datetime.now(timezone.utc).isoformat(),
    "target_repository_commit": commit,
    "target_tree": tree,
    "target_compose_sha256": compose_sha256,
    "state_hash_excludes": ["created_at", "updated_at", "User.password_digest"],
    "seeded_state": json.loads(seed_state),
}
Path(path).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print(json.dumps(record, indent=2))
PY

echo "Isolated target is ready; keep '$project_name' running for discovery and validation."
