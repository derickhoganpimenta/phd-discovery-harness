#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" != "--apply" || $# -ne 2 ]]; then
  echo "Usage: $0 --apply sasi-demo-target-<run-token>" >&2
  exit 2
fi
project_name="$2"
if [[ ! "$project_name" =~ ^sasi-demo-target-[a-zA-Z0-9][a-zA-Z0-9_-]{0,48}$ ]]; then
  echo "Refusing unsafe Compose project name: $project_name" >&2
  exit 2
fi
repo_root="$(git rev-parse --show-toplevel)"
compose_file="$repo_root/bases/phd-pilot-base/docker-compose.yml"
docker compose --env-file /dev/null --project-name "$project_name" --file "$compose_file" down --volumes --remove-orphans
pid_volume="${project_name}_demo_pids"
if docker volume inspect "$pid_volume" >/dev/null 2>&1; then
  docker volume rm "$pid_volume"
fi
echo "Removed only isolated target project '$project_name' and its volumes."
