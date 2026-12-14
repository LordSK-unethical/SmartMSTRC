#!/usr/bin/env python3
"""Stage 4 browser integration tests for the Smart MSRTC test clients.

This harness drives the real FastAPI backend and the static-served HTML
clients with Playwright using the system Google Chrome. It is a development-only
test tool: it is not imported by, and does not modify, the backend.

Prerequisites (see client-testing/README.md):
  * backend running on http://127.0.0.1:8000
     SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD set so an administrator exists
  * client-testing served on http://127.0.0.1:3000 (a CORS-allowed origin)
  * playwright importable (e.g. PYTHONPATH=/tmp/msrtc-bt-libs)

Run:
  PYTHONPATH=/tmp/msrtc-bt-libs python3 client-testing/tests/browser_test.py
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

API = "http://127.0.0.1:8000/api/v1"
CLIENT = "http://127.0.0.1:3000"
ADMIN_EMAIL = "dev.admin@example.com"
ADMIN_PASSWORD = "AdminLocal!2345"

SHOTS = Path(__file__).resolve().parent / "screenshots"
RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL"), "-", name, ("| " + detail if detail else ""))


def http(method: str, path: str, payload: dict | None = None, token: str | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read()
            return resp.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return exc.code, (json.loads(body) if body else None)


def wait_text_in(page, selector: str, needle: str, timeout: int = 10000) -> bool:
    try:
        page.wait_for_function(
            "(a) => { const n = document.querySelector(a.s); return n && n.innerText.toLowerCase().includes(a.t); }",
            arg={"s": selector, "t": needle.lower()},
            timeout=timeout,
        )
        return True
    except Exception:
        return False


# --------------------------------------------------------------- provisioning


def provision() -> dict:
    suffix = str(int(time.time()))
    password = "LocalTest!2345"
    creds = {
        "pax_email": f"stage4.pax.{suffix}@example.com",
        "reject_email": f"stage4.reject.{suffix}@example.com",
        "cond_email": f"stage4.cond.{suffix}@example.com",
        "password": password,
        "new_password": "LocalTest!23456",
    }

    # NOTE: creds["pax_email"] is intentionally NOT registered here so the
    # passenger UI test can exercise a fresh registration.
    st, body = http("POST", "/auth/register", {"email": creds["reject_email"], "password": password})
    assert st == 201, (st, body)

    st, body = http("POST", "/auth/register", {
        "email": creds["cond_email"], "password": password, "full_name": "Stage4 Conductor",
    })
    assert st == 201, (st, body)
    cond_id = body["data"]["user_id"]

    st, body = http("POST", "/auth/login", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert st == 200, (st, body)
    admin_token = body["data"]["access_token"]

    st, body = http("PATCH", f"/admin/users/{cond_id}/role", {"role": "conductor"}, admin_token)
    assert st == 200, (st, body)
    creds["cond_promoted"] = body["data"]["role"]
    return creds


# ------------------------------------------------------------------ passenger


def test_passenger(page, creds: dict) -> None:
    page.goto(CLIENT + "/passenger/index.html")
    page.wait_for_selector("#searchForm", timeout=10000)
    check("passenger 1: interface loads", page.locator("#searchForm").is_visible())
    page.screenshot(path=str(SHOTS / "passenger_01_home.png"), full_page=True)

    # 3. valid search
    page.fill("#searchFrom", "Kolhapur")
    page.fill("#searchTo", "Satara")
    page.click("#searchBtn")
    page.wait_for_selector("#searchResults .route-card", timeout=10000)
    n = page.locator("#searchResults .route-card").count()
    check("passenger 3: valid search returns routes", n >= 1, f"{n} route card(s)")
    page.screenshot(path=str(SHOTS / "passenger_02_results.png"), full_page=True)

    # 5-7. open route details (stops)
    page.locator("#searchResults .route-card button").first.click()
    page.wait_for_selector("#routeDetail h2:has-text('Ordered stops')", timeout=10000)
    stops = page.locator("#routeDetail .stop-list li").count()
    check("passenger 6: ordered stops shown", stops >= 1, f"{stops} stop(s)")
    geom = page.locator("#routeDetail h2:has-text('Route geometry')").count()
    check("passenger 7: geometry section rendered", geom == 1)
    page.screenshot(path=str(SHOTS / "passenger_03_route_detail.png"), full_page=True)

    # 4. nonexistent location -> backend 404 -> error state (not "empty")
    page.click("button.nav__btn[data-view='search']")
    page.fill("#searchFrom", "Atlantis")
    page.fill("#searchTo", "El Dorado")
    page.click("#searchBtn")
    ok = wait_text_in(page, "#searchMessage", "no stop matches") or wait_text_in(page, "#searchMessage", "search failed")
    check("passenger 4: nonexistent locations surface an error", ok,
          page.locator("#searchMessage").inner_text()[:110])

    # 4b. both stops resolve but no route connects them -> genuine empty state
    page.fill("#searchFrom", "Pune")
    page.fill("#searchTo", "Mumbai Central")
    page.click("#searchBtn")
    page.wait_for_selector("#searchResults .state--empty", timeout=10000)
    check("passenger 4b: unconnected-but-valid search shows empty state", True)

    # 10. register
    page.click("button.nav__btn[data-view='account']")
    page.fill("#regEmail", creds["pax_email"])
    page.fill("#regPassword", creds["password"])
    page.fill("#regName", "Stage4 Passenger")
    page.click("#registerBtn")
    ok = wait_text_in(page, "#accountMessage", "created")
    check("passenger 10: registration succeeds", ok, page.locator("#accountMessage").inner_text()[:90])

    # 11. duplicate registration
    page.fill("#regEmail", creds["pax_email"])
    page.fill("#regPassword", creds["password"])
    page.click("#registerBtn")
    ok = wait_text_in(page, "#accountMessage", "already")
    check("passenger 11: duplicate registration rejected", ok,
          page.locator("#accountMessage").inner_text()[:90])

    # 12. login
    page.fill("#loginEmail", creds["pax_email"])
    page.fill("#loginPassword", creds["password"])
    page.click("#loginBtn")
    page.wait_for_selector("#profilePanel:not([hidden])", timeout=10000)
    role = page.locator("#profileRole").inner_text().strip().lower()
    check("passenger 13: profile visible after login", role == "passenger", f"role={role}")
    page.screenshot(path=str(SHOTS / "passenger_04_account.png"), full_page=True)

    # 14. update profile
    page.fill("#updName", "Stage4 Passenger Updated")
    page.click("#updateBtn")
    ok = wait_text_in(page, "#accountMessage", "profile updated")
    check("passenger 14: profile update succeeds", ok, page.locator("#accountMessage").inner_text()[:90])

    # 15. change password
    page.fill("#curPassword", creds["password"])
    page.fill("#newPassword", creds["new_password"])
    page.click("#changePwBtn")
    ok = wait_text_in(page, "#accountMessage", "password changed")
    check("passenger 15: password change succeeds", ok, page.locator("#accountMessage").inner_text()[:90])

    # 16. logout
    page.click("#logoutBtn")
    page.wait_for_selector("#authForms:not([hidden])", timeout=10000)
    check("passenger 16: logout restores auth forms", True)

    # 17. authenticated request after logout
    has_token = page.evaluate("window.MSRTC.auth.isAuthenticated()")
    stored = page.evaluate("window.sessionStorage.getItem('msrtc.token')")
    check("passenger 17: local session cleared after logout", (has_token is False and stored is None),
          f"isAuthenticated={has_token} storageToken={stored}")


# ------------------------------------------------------------------ conductor


def test_conductor(page, creds: dict) -> None:
    # 2. access without authentication
    page.goto(CLIENT + "/conductor/index.html")
    page.wait_for_selector("#loginGate:not([hidden])", timeout=10000)
    check("conductor 2: unauthenticated access blocked by gate",
          page.locator("#conductorApp").is_hidden())
    page.screenshot(path=str(SHOTS / "conductor_01_gate.png"), full_page=True)

    # 7. passenger account is rejected by the role gate
    page.fill("#conEmail", creds["reject_email"])
    page.fill("#conPassword", creds["password"])
    page.click("#conLoginBtn")
    ok = wait_text_in(page, "#loginMessage", "not \"conductor\"")
    check("conductor 7/8: passenger account rejected", ok and page.locator("#conductorApp").is_hidden(),
          page.locator("#loginMessage").inner_text()[:90])

    # 3/4. conductor login + role verification
    page.fill("#conEmail", creds["cond_email"])
    page.fill("#conPassword", creds["password"])
    page.click("#conLoginBtn")
    page.wait_for_selector("#conductorApp:not([hidden])", timeout=10000)
    role = page.locator("#dashRole").inner_text().strip().lower()
    check("conductor 4: conductor role verified in dashboard", role == "conductor", f"role={role}")
    page.screenshot(path=str(SHOTS / "conductor_02_dashboard.png"), full_page=True)

    # 5/6. inspect routes, stops, services, fares
    page.click("button.nav__btn[data-view='routes']")
    page.wait_for_selector("#routesList .route-card", timeout=10000)
    check("conductor 5: routes list loads", page.locator("#routesList .route-card").count() >= 1)

    page.fill("#routesSearch", "Mumbai")
    page.click("#routesFilterBtn")
    page.wait_for_selector("#routesList .route-card", timeout=10000)
    card = page.locator("#routesList .route-card").filter(has_text="Pune").first
    card.locator("button").click()
    page.wait_for_selector("#routeDetail h2:has-text('Observed services')", timeout=10000)
    svc_rows = page.locator("#routeDetail h2:has-text('Observed services')").count()
    fare_rows = page.locator("#routeDetail h2:has-text('Observed fares')").count()
    check("conductor 6: route detail with services + fares", svc_rows == 1 and fare_rows == 1)
    page.screenshot(path=str(SHOTS / "conductor_03_route_detail.png"), full_page=True)

    # 7/8. authorization probes
    page.click("button.nav__btn[data-view='authz']")
    page.click("#runProbesBtn")
    try:
        page.wait_for_function(
            "() => document.querySelectorAll('#authzResults .probe').length >= 5", timeout=20000
        )
        probe_count = page.locator("#authzResults .probe").count()
    except Exception:
        probe_count = page.locator("#authzResults .probe").count()
    check("conductor 8: authorization probes ran", probe_count == 5, f"{probe_count} probes")

    admin_probe = page.locator("#authzResults .probe").filter(has_text="/admin/users").inner_text()
    check("conductor 8: admin endpoint forbidden for conductor (403)", "403" in admin_probe,
          admin_probe.replace("\n", " ")[:110])
    unauth_probe = page.locator("#authzResults .probe").filter(has_text="Unauthenticated GET /auth/me").inner_text()
    check("conductor 8: unauthenticated /auth/me returns 401", "401" in unauth_probe,
          unauth_probe.replace("\n", " ")[:110])
    page.screenshot(path=str(SHOTS / "conductor_04_authz.png"), full_page=True)

    # logout clears local state
    page.click("#headerLogoutBtn")
    page.wait_for_selector("#loginGate:not([hidden])", timeout=10000)
    cleared = page.evaluate("window.MSRTC.auth.isAuthenticated()")
    check("conductor: logout clears local session", cleared is False and page.locator("#conductorApp").is_hidden())


# -------------------------------------------------------------------- general


def test_general(page) -> None:
    page.goto(CLIENT + "/passenger/index.html")
    page.wait_for_selector("#searchForm", timeout=10000)
    page.evaluate("window.MSRTC.config.setApiBase('http://127.0.0.1:9/api/v1')")
    page.fill("#searchFrom", "A")
    page.fill("#searchTo", "B")
    page.click("#searchBtn")
    ok = wait_text_in(page, "#searchMessage", "cannot reach", timeout=8000)
    check("general: backend-unavailable network error surfaced", ok,
          page.locator("#searchMessage").inner_text()[:110])


def api_contract_checks() -> None:
    st, body = http("GET", "/health")
    check("api: GET /health", st == 200 and body.get("success") is True, f"HTTP {st}")

    st, body = http("GET", "/routes?page=2&limit=3")
    pg = (body or {}).get("meta", {}).get("pagination", {})
    check("api: pagination page=2 limit=3", st == 200 and pg.get("page") == 2 and len(body["data"]) == 3,
          f"HTTP {st} page={pg.get('page')} items={len((body or {}).get('data', []))}")

    st, body = http("GET", "/routes?limit=101")
    check("api: limit>max_page_size returns 400", st == 400, f"HTTP {st}")

    st, body = http("GET", "/routes/DOES_NOT_EXIST")
    check("api: unknown route returns 404", st == 404, f"HTTP {st}")

    st, body = http("GET", "/search?from=Pune&to=Mumbai%20Central")
    check("api: resolvable-but-unconnected search returns 200 with 0 results",
          st == 200 and (body or {}).get("data", {}).get("result_count") == 0, f"HTTP {st}")

    st, body = http("GET", "/search?from=Nowhere&to=Elsewhere")
    check("api: unknown origin returns 404 RESOURCE_NOT_FOUND",
          st == 404 and (body or {}).get("error", {}).get("code") == "RESOURCE_NOT_FOUND", f"HTTP {st}")

    st, body = http("GET", "/auth/me")
    check("api: unauthenticated /auth/me returns 401", st == 401, f"HTTP {st}")


# ----------------------------------------------------------------------- main


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    creds = provision()
    check("setup: conductor account provisioned via admin role change",
          creds["cond_promoted"] == "conductor", creds["cond_email"])

    api_contract_checks()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 1200, "height": 900})
        test_passenger(ctx.new_page(), creds)
        ctx.close()

        ctx = browser.new_context(viewport={"width": 1200, "height": 900})
        test_conductor(ctx.new_page(), creds)
        ctx.close()

        ctx = browser.new_context()
        test_general(ctx.new_page())
        ctx.close()
        browser.close()

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    total = len(RESULTS)
    print("\n===== SUMMARY =====")
    print(f"{passed}/{total} checks passed")
    for name, ok, detail in RESULTS:
        if not ok:
            print("  FAILED:", name, "|", detail)
    print("screenshots:", SHOTS)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
