"""Network helpers for discovery against local vs external targets."""

from __future__ import annotations

import socket
from urllib.parse import urlparse

from agent.access.detector import BlockDetection

LOCAL_HOSTS = {"localhost", "127.0.0.1", "host.docker.internal"}


def is_local_target(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in LOCAL_HOSTS or host.endswith(".localhost")


def default_port(url: str) -> int:
    parsed = urlparse(url)
    if parsed.port:
        return parsed.port
    return 443 if parsed.scheme == "https" else 80


def probe_tcp(host: str, port: int, timeout: float = 5.0) -> bool:
    try:
        addr = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4]
        with socket.create_connection(addr, timeout=timeout):
            return True
    except OSError:
        return False


def check_external_target_reachable(target_url: str) -> BlockDetection | None:
    """Fail fast when Docker cannot reach the public internet."""
    if is_local_target(target_url):
        return None

    host = urlparse(target_url).hostname
    if not host:
        return BlockDetection(
            blocked=True,
            block_type="network_unreachable",
            signals={"url": target_url},
            owner_message="Target URL is invalid or missing a hostname.",
        )

    port = default_port(target_url)
    if probe_tcp(host, port):
        return None

    return BlockDetection(
        blocked=True,
        block_type="network_unreachable",
        signals={"url": target_url, "host": host, "port": port},
        owner_message=(
            "The discovery worker cannot reach this external host from Docker. "
            "Local targets (host.docker.internal) work, but outbound HTTPS appears blocked "
            "(common with VPN/firewall/Docker Desktop settings). See docs/local-setup.md."
        ),
    )


def build_network_remediation(target_url: str, owner_email: str, signals: dict) -> str:
    host = signals.get("host", urlparse(target_url).hostname)
    return f"""Subject: Docker outbound network required for external discovery

Target system: {target_url}
Contact (platform owner): {owner_email}
Issue: discovery worker cannot open TCP connections to {host} from inside Docker.

Checks on the machine running Docker Compose:
1. From the host: curl -I --max-time 10 {target_url}
2. From the agent container:
   docker compose exec agent-worker curl -I --max-time 10 {target_url}
   (or use the Python probe documented in docs/local-setup.md)

If the host succeeds but the container fails:
- Disable VPN split-tunnel blocking Docker, or allow Docker Desktop through the firewall
- Restart Docker Desktop after network changes
- On Linux only, you may run agent-worker with network_mode: host (not supported on Docker Desktop for Mac)

After outbound access works, retry discovery from the harness UI.
"""
