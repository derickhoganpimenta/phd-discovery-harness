#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" != "--apply" || $# -ne 2 ]]; then
  echo "Usage: $0 --apply sasi-target-<run-token>" >&2
  exit 2
fi
project_name="$2"
if [[ ! "$project_name" =~ ^sasi-target-[a-z0-9][a-z0-9-]{0,48}$ ]]; then
  echo "Refusing unsafe Compose project name: $project_name" >&2
  exit 2
fi

repo_root="$(git rev-parse --show-toplevel)"
compose_file="$repo_root/bases/phd-pilot-base/docker-compose.yml"
docker compose --project-name "$project_name" --file "$compose_file" down --volumes --remove-orphans
echo "Removed only target Compose project '$project_name' and its volumes."
