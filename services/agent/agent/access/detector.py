"""Access block detection during discovery."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class BlockDetection:
    blocked: bool
    block_type: str
    signals: dict
    owner_message: str


CAPTCHA_PATTERNS = [
    r"recaptcha", r"hcaptcha", r"turnstile", r"captcha", r"g-recaptcha"
]
BOT_PATTERNS = [
    r"just a moment", r"cloudflare", r"cf-browser-verification", r"datadome", r"akamai"
]
RATE_LIMIT_PATTERNS = [r"too many requests", r"rate limit", r"retry-after"]
WAF_PATTERNS = [r"access denied", r"forbidden", r"request blocked"]


def classify(page_url: str, status: int | None, title: str, body: str, headers: dict | None = None) -> BlockDetection | None:
    headers = headers or {}
    combined = f"{title}\n{body}".lower()
    header_str = str(headers).lower()

    if status == 429 or any(re.search(p, combined) for p in RATE_LIMIT_PATTERNS):
        return BlockDetection(
            blocked=True,
            block_type="rate_limit",
            signals={"http_status": status, "title": title, "url": page_url},
            owner_message="Discovery was blocked by rate limiting on the target system.",
        )

    if any(re.search(p, combined) for p in CAPTCHA_PATTERNS):
        return BlockDetection(
            blocked=True,
            block_type="captcha",
            signals={"title": title, "url": page_url},
            owner_message="A CAPTCHA challenge was detected and blocks automated discovery.",
        )

    if any(re.search(p, combined) for p in BOT_PATTERNS) or "cf-mitigated" in header_str:
        return BlockDetection(
            blocked=True,
            block_type="bot_protection",
            signals={"title": title, "url": page_url},
            owner_message="Bot protection (e.g. Cloudflare) is blocking the discovery agent.",
        )

    if status == 403 and any(re.search(p, combined) for p in WAF_PATTERNS):
        return BlockDetection(
            blocked=True,
            block_type="waf",
            signals={"http_status": status, "title": title},
            owner_message="A WAF returned 403 Forbidden during discovery.",
        )

    return None


def build_remediation(block_type: str, target_url: str, owner_email: str, signals: dict) -> str:
    return f"""Subject: Request to allow authorized API discovery access

Target system: {target_url}
Contact (platform owner): {owner_email}
Block type detected: {block_type}
Page: {signals.get('url', target_url)}
HTTP status: {signals.get('http_status', 'n/a')}

Requested actions for the target system's infrastructure/security team:
1. Allowlist discovery worker egress IP ranges used by PhD Discovery Harness
2. Disable or bypass bot/CAPTCHA challenges for authorized test credentials during discovery windows
3. Configure target forward headers (captcha token / origin) in the harness if authorized by the system owner
4. Relax aggressive rate limits on login and navigation routes used by the agent
5. Confirm target login credentials are valid and the login page is reachable

Evidence: see attached screenshot and response metadata in the discovery harness UI.
After changes are applied, the platform owner can click "Retry discovery".
"""
