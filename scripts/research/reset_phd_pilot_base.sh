#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 --apply sasi-target-<run-token> <run-token>" >&2
  echo "This destroys only the Compose volumes in the named sasi-target project." >&2
}

if [[ "${1:-}" != "--apply" || $# -ne 3 ]]; then
  usage
  exit 2
fi

project_name="$2"
run_token="$3"
if [[ ! "$project_name" =~ ^sasi-target-[a-z0-9][a-z0-9-]{0,48}$ ]]; then
  echo "Refusing unsafe Compose project name: $project_name" >&2
  exit 2
fi
if [[ ! "$run_token" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$ ]]; then
  echo "Refusing unsafe run token: $run_token" >&2
  exit 2
fi

repo_root="$(git rev-parse --show-toplevel)"
compose_file="$repo_root/bases/phd-pilot-base/docker-compose.yml"
output_dir="$repo_root/research/experiments/sasi-controlled-v1/resets"
output_file="$output_dir/$run_token.json"
if [[ ! -f "$compose_file" ]]; then
  echo "Target Compose file not found: $compose_file" >&2
  exit 2
fi
if [[ -e "$output_file" ]]; then
  echo "Reset record already exists; refusing to overwrite: $output_file" >&2
  exit 2
fi
if [[ -n "$(git -C "$repo_root" status --porcelain --untracked-files=all -- bases/phd-pilot-base)" ]]; then
  echo "Target source has local changes; commit it before creating a reproducible reset." >&2
  exit 2
fi

target_commit="$(git -C "$repo_root" rev-parse HEAD)"
target_tree="$(git -C "$repo_root" rev-parse 'HEAD:bases/phd-pilot-base')"
compose=(docker compose --env-file /dev/null --project-name "$project_name" --file "$compose_file")
export DATABASE_USER=postgres DATABASE_PASSWORD=postgres DATABASE_NAME=phd_pilot_base_development

if curl --fail --silent http://localhost:3000/up >/dev/null 2>&1; then
  echo "Port 3000 already serves an application; refusing to start a second target." >&2
  echo "Stop the existing target explicitly, then retry with a unique run token." >&2
  exit 3
fi
if nc -z 127.0.0.1 5432 >/dev/null 2>&1; then
  echo "Port 5432 is occupied; refusing to start the target database." >&2
  exit 3
fi

echo "Resetting isolated project '$project_name' for run '$run_token'."
echo "Only this project's containers, networks, and volumes will be removed."
"${compose[@]}" down --volumes --remove-orphans
"${compose[@]}" up --build --detach
ready=0
for attempt in $(seq 1 60); do
  if curl --fail --silent http://localhost:3000/up >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" -ne 1 ]]; then
  echo "Target did not become healthy at http://localhost:3000/up." >&2
  "${compose[@]}" logs --no-color --tail=100 >&2 || true
  exit 4
fi
"${compose[@]}" exec --no-TTY web bin/rails db:seed

seed_state="$("${compose[@]}" exec --no-TTY web bin/rails runner '
  require "json"
  require "digest"
  classes = %w[User Member MembershipPlan Membership ClassSession Enrollment NotificationLog]
  state = classes.to_h do |name|
    model = name.safe_constantize
    abort "Missing seeded model: #{name}" unless model
    rows = model.order(:id).map { |record| record.attributes.except("created_at", "updated_at").sort.to_h }
    [name, {count: rows.length, sha256: Digest::SHA256.hexdigest(JSON.generate(rows))}]
  end
  puts JSON.generate(state)
')"

mkdir -p "$output_dir"
python3 - "$output_file" "$run_token" "$project_name" "$target_commit" "$target_tree" "$seed_state" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

path, run_token, project_name, commit, tree, seed_state = sys.argv[1:]
record = {
    "run_token": run_token,
    "compose_project": project_name,
    "reset_at_utc": datetime.now(timezone.utc).isoformat(),
    "target_repository_commit": commit,
    "target_tree": tree,
    "seeded_state": json.loads(seed_state),
}
Path(path).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
print(json.dumps(record, indent=2))
PY

echo "Target is ready for discovery. Keep '$project_name' running until its run and smoke checks finish."
