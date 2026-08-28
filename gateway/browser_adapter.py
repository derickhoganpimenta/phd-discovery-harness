"""Browser-backed execution against target portal."""

from __future__ import annotations

from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

from browser_launch import launch_browser, normalize_browser_channel, resolve_browser_channel
from errors import InvalidTargetCredentials
from forward_headers import forward_headers_dict

SESSIONS: dict[str, dict] = {}
LOGIN_PATH_HINTS = ("/session/new", "/login", "/sign_in", "/users/sign_in")
INVALID_CREDENTIAL_HINTS = (
    "invalid email or password",
    "invalid credentials",
    "incorrect password",
    "authentication failed",
)


def rewrite_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.hostname in ("localhost", "127.0.0.1"):
        return parsed._replace(netloc=f"host.docker.internal:{parsed.port or 80}").geturl()
    return url


def target_auth_configured(target: dict) -> bool:
    return bool(
        target.get("target_login_email")
        and target.get("target_login_password")
        and target.get("target_login_url")
    )


def resolve_login_url(base: str, login_url: str) -> str:
    if login_url.startswith("http://") or login_url.startswith("https://"):
        return rewrite_url(login_url)
    return urljoin(base, login_url)


def still_on_login_page(url: str) -> bool:
    path = (urlparse(str(url)).path or "").lower()
    return any(hint in path for hint in LOGIN_PATH_HINTS)


def assert_login_succeeded(page) -> None:
    body = ""
    try:
        body = (page.inner_text("body") or "")[:5000].lower()
    except Exception:
        pass
    if any(hint in body for hint in INVALID_CREDENTIAL_HINTS) or still_on_login_page(page.url):
        raise InvalidTargetCredentials("Invalid credentials")


def login_target(
    slug: str,
    target: dict,
    email: str | None = None,
    password: str | None = None,
    browser_channel: str | None = None,
) -> str:
    """Create a target session. Runtime callers must supply credentials when the portal requires login."""
    base = rewrite_url(target["normalized_url"])
    headers = forward_headers_dict(target.get("target_forward_headers_json"))
    channel = (
        normalize_browser_channel(browser_channel)
        if browser_channel is not None
        else resolve_browser_channel(target)
    )

    if not target_auth_configured(target):
        token = f"{slug}:anonymous"
        SESSIONS[token] = {
            "cookies": [],
            "base_url": base,
            "anonymous": True,
            "forward_headers": headers,
            "browser_channel": channel,
        }
        return token

    if not email or not password:
        raise ValueError("email and password are required for this target")

    token = f"{slug}:{email}:{channel}" if browser_channel is not None else f"{slug}:{email}"
    login_url = resolve_login_url(base, target["target_login_url"])

    with sync_playwright() as p:
        browser = None
        try:
            browser = launch_browser(p, channel=channel, headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                extra_http_headers=headers or None,
            )
            page = context.new_page()
            page.goto(login_url, wait_until="domcontentloaded")
            page.wait_for_selector('input[name="email"], input#email', timeout=15000)
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except Exception:
                pass
            page.fill('input[name="email"], input#email', email)
            page.fill('input[name="password"], input#password', password)
            page.click('input[type="submit"], button[type="submit"]')
            try:
                page.wait_for_url(lambda url: not still_on_login_page(url), timeout=15000)
            except Exception:
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
            assert_login_succeeded(page)
            cookies = context.cookies()
        finally:
            if browser is not None:
                browser.close()

    SESSIONS[token] = {
        "cookies": cookies,
        "base_url": base,
        "forward_headers": headers,
        "browser_channel": channel,
    }
    return token


def resolve_target_session(slug: str, authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise ValueError("target session required")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise ValueError("target session required")
    session = SESSIONS.get(token)
    if not session:
        raise ValueError("invalid or expired target session token")
    if not token.startswith(f"{slug}:"):
        raise ValueError("session token does not match this API")
    return token
