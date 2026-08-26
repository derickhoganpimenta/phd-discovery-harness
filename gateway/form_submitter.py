"""Submit Rails HTML forms without relying on Turbo-driven clicks."""

from __future__ import annotations

from typing import Any

from errors import TargetValidationError


def extract_rails_form(page, *, expected_path: str | None = None) -> dict:
    form = page.evaluate(
        """
        () => {
          const forms = [...document.querySelectorAll('form')];
          const form =
            forms.find((candidate) => candidate.querySelector('input[name*="["]')) ||
            forms.find((candidate) => (candidate.getAttribute('method') || '').toLowerCase() === 'post') ||
            forms[0];
          if (!form) return null;

          const data = {};
          new FormData(form).forEach((value, key) => {
            data[key] = value;
          });

          const methodInput = form.querySelector('input[name="_method"]');
          const httpMethod = methodInput
            ? methodInput.value
            : (form.getAttribute('method') || 'post');

          return {
            action: form.action,
            method: httpMethod.toLowerCase(),
            data,
          };
        }
        """
    )
    if not form:
        raise TargetValidationError("No HTML form found on the page.")

    action = form.get("action", "")
    if expected_path and expected_path not in action:
        raise TargetValidationError(
            f"Expected resource form for {expected_path}, found form action {action}. "
            "Create a target session first (POST /v1/session) and use a valid Bearer token."
        )

    return form


def submit_rails_form(page, *, expected_path: str | None = None) -> dict[str, Any]:
    """Submit the loaded Rails form using the browser session cookies."""
    form_data = page.evaluate(
        """
        () => {
          const forms = [...document.querySelectorAll('form')];
          const form =
            forms.find((candidate) => candidate.querySelector('input[name*="["]')) ||
            forms.find((candidate) => (candidate.getAttribute('method') || '').toLowerCase() === 'post') ||
            forms[0];
          if (!form) return null;

          const data = {};
          new FormData(form).forEach((value, key) => {
            data[key] = value;
          });

          const methodInput = form.querySelector('input[name="_method"]');
          const httpMethod = methodInput
            ? methodInput.value
            : (form.getAttribute('method') || 'post');

          return {
            action: form.action,
            method: httpMethod.toLowerCase(),
            data,
          };
        }
        """
    )
    if not form_data:
        page.locator('input[type="submit"], button[type="submit"]').first.click()
        page.wait_for_load_state("networkidle", timeout=20000)
        return {"http_status": None, "url": page.url, "submitted": False, "ok": False}

    action = form_data.get("action", "")
    if expected_path and expected_path not in action:
        raise TargetValidationError(
            f"Expected resource form for {expected_path}, found form action {action}. "
            "Create a target session first (POST /v1/session) and use a valid Bearer token."
        )

    method = form_data["method"].upper()
    payload = dict(form_data["data"])
    if method != "POST" and "_method" in payload:
        payload.pop("_method", None)

    response = page.request.fetch(
        form_data["action"],
        method=method,
        form=payload,
        max_redirects=0,
    )

    redirect_url = response.headers.get("location")
    success = response.ok or response.status in {302, 303, 307, 308}

    result: dict[str, Any] = {
        "submitted": True,
        "http_status": response.status,
        "url": redirect_url or response.url,
        "ok": success,
    }
    if not success:
        result["body_preview"] = response.text()[:1000]
    return result
