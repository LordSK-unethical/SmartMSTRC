# Smart MSRTC — Stage 4 manual testing guide

Step-by-step instructions to test the Passenger and Conductor test clients against
the real FastAPI backend on the current Ubuntu development machine.

---

## 0. Prerequisites

* Repo at `/run/media/lordsk/DriveX/Smart MSRTC`
* Two terminals (backend + static file server)
* A browser (Chrome or Firefox)

---

## 1. Start the backend (Terminal 1)

```bash
cd "/run/media/lordsk/DriveX/Smart MSRTC/backend"

SEED_ADMIN_EMAIL=dev.admin@example.com \
SEED_ADMIN_PASSWORD='AdminLocal!2345' \
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Wait for `Uvicorn running on http://127.0.0.1:8000`.

Verify:

```bash
curl -s http://127.0.0.1:8000/api/v1/health
```

Expect `{"success":true, ..., "data_source":"mock"}`.

> The `SEED_ADMIN_*` variables are only needed for section 5 (conductor
> provisioning). Omit them if you do not need an administrator.

---

## 2. Serve the clients (Terminal 2)

```bash
cd "/run/media/lordsk/DriveX/Smart MSRTC/client-testing"
python3 -m http.server 3000 --bind 127.0.0.1
```

> The clients must be served over HTTP on port 3000 — that origin is in the
> backend's CORS allow-list. Do **not** open the files with `file://` (Origin
> `null` is blocked by CORS).

---

## 3. Test the Passenger client

Open: <http://127.0.0.1:3000/passenger/index.html>

**A. Search (happy path)**
1. From = `Kolhapur`, To = `Satara` → click **Search**.
2. Expect 1 route card with sequence badges and a **View route details** button.

**B. Route details**
3. Click **View route details**. Expect *Ordered stops* (with `coordinate:` badges),
   *Route geometry*, *Observed services*, *Observed fares*.
   An **Approximate geometry** warning is correct for mock data
   (`official_geometry: false`).

**C. Error vs empty (distinct states)**
4. From = `Atlantis`, To = `El Dorado` → **Search** → *Search failed* error
   (`No stop matches the origin 'Atlantis'`, HTTP 404).
5. From = `Pune`, To = `Mumbai Central` → **Search** → **empty state**. This is
   HTTP 200 with 0 results; reverse journeys are not inferred.

**D. Browse routes**
6. **Routes** tab → filter District `Pune` → check the pagination summary; open a
   card (e.g. Mumbai Central → Pune) to see services (operating days show
   *Unknown / not recorded*) and fares (INR 320).

**E. Account lifecycle**
7. **Account** tab → Email/Password → **Register** → "Account created".
8. **Register again** with the same email → "Email already registered" (409).
9. **Log in** → profile panel appears with role `passenger`.
10. Change *Full name* → **Save changes** → "Profile updated".
11. Enter current + new password → **Change password**.
12. **Log out** → auth forms return; the local token is cleared.

**F. Connection**
13. **Backend connection** → **Test connection** → shows `OK · … · local`.

---

## 4. Test the Conductor client

Open: <http://127.0.0.1:3000/conductor/index.html>

**A. Unauthenticated gate**
1. Expect the **Conductor sign-in** card; the dashboard is not shown.

**B. Reject a non-conductor**
2. Register a passenger first (Passenger client §3E), then sign in here with it.
3. Expect *Access denied — role "passenger", not "conductor"*; the session is
   cleared and you stay on the gate. This proves there is no bypass.

---

## 5. Provision a conductor test account

The mock provider seeds no conductor — promote a passenger through the backend's
own admin endpoint:

```bash
# 1. Log in as admin, capture token
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"dev.admin@example.com","password":"AdminLocal!2345"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['data']['access_token'])")

# 2. Register a fresh passenger, capture its user_id
UID=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"myconductor@example.com","password":"LocalTest!2345"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['data']['user_id'])")

# 3. Promote to conductor
curl -s -X PATCH "http://127.0.0.1:8000/api/v1/admin/users/$UID/role" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"role":"conductor"}'
```

Expect `"role":"conductor"` in the response.

---

## 6. Continue the Conductor tests

**A. Sign in as the conductor**
4. Email `myconductor@example.com`, password `LocalTest!2345` → **Sign in**.
5. The dashboard appears; the role badge shows `conductor`. The **Assignments**
   panel must read *Not implemented by the backend* (honest, not faked).

**B. Inspect data**
6. **Routes** tab → filter `Mumbai` → open the Pune route → confirm *Ordered stops*,
   *Route geometry*, *Observed services*, *Observed fares* render.

**C. Authorization probes**
7. **Authorization** tab → **Run probes**. Expect all five *as expected*:
   - Unauthenticated `/auth/me` → 401
   - Conductor `/auth/me` → 200
   - Conductor `/admin/users` → **403** (admin-only)
   - Invalid token `/auth/me` → 401
   - Unauthenticated `/routes` → 200 (public data)

**D. Logout**
8. **Log out** → returns to the gate; the local session is cleared.

---

## 7. General / failure cases

* Stop the backend (Ctrl-C in Terminal 1) → any action shows
  `Cannot reach the backend at http://127.0.0.1:8000/api/v1`.
  Restart it and retry.

---

## 8. Optional: run everything automatically (Playwright)

With both servers running:

```bash
python3 -m pip install --quiet --target /tmp/msrtc-bt-libs playwright

PYTHONPATH=/tmp/msrtc-bt-libs python3 \
  "/run/media/lordsk/DriveX/Smart MSRTC/client-testing/tests/browser_test.py"
```

It provisions its own conductor, runs the passenger + conductor + general
scenarios, prints a PASS/FAIL summary, and writes screenshots to
`tests/screenshots/`.

---

## Quick reference

| What | Value |
|---|---|
| Backend | `http://127.0.0.1:8000/api/v1` |
| Clients server | `http://127.0.0.1:3000` |
| Passenger UI | `http://127.0.0.1:3000/passenger/index.html` |
| Conductor UI | `http://127.0.0.1:3000/conductor/index.html` |
| Admin (if seeded) | `dev.admin@example.com` / `AdminLocal!2345` |

> Mock accounts are held in memory only. Restarting the backend wipes registered
> users, so re-provision the conductor account after a restart.
