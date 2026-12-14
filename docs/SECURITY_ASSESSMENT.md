# Security Assessment

## Strengths (verified in code + tests)

- Passwords: Argon2id (t=3, 64 MiB, p=4); plaintext never stored/logged/returned;
  policy 8–128 chars validated pre-hash; no silent truncation.
- JWT: alg allow-list (HS256/384/512) pinned from config — token-claimed alg
  never trusted (`alg:none` rejected); claims minimal (`sub,role,type,iat,exp,iss,jti`);
  issuer + expiry + type verified.
- Login: generic failure for unknown user vs wrong password; Argon2 dummy-hash
  timing equalisation; correct password on suspended/disabled → 403.
- Registration: password-only schema, `extra="forbid"` — no role field exists;
  passenger is the only public role. Conductor/admin provisioned by admin only.
- Authorization centralised in `deps.py`: 401 (+RFC 6750 challenge) vs 403 split;
  `/admin/*` administrator-only; current user reloaded + ACTIVE-checked per request.
- Config: dev JWT secret and seed-admin credentials refused in
  staging/production (startup fails); validation errors never echo secrets;
  unknown settings rejected.
- Transport hygiene: request-id propagation, sensitive query-param redaction in
  logs, no stack traces to clients, CORS wildcard never combined with credentials.

## Residual risks (accepted/documented, not hidden)

1. **No rate limiting** on `/auth/*` (D-H4). Argon2 cost per-worker mitigates
   stuffing but enables CPU-exhaustion. Proper fix needs shared counters —
   deferred to a deliberate design (documented in backend README).
2. **No token revocation** (D-H3): logout is client-side; password change does
   not invalidate outstanding tokens (30-min expiry bounds exposure).
3. **Mock users in-process** until Phase 4: per-process storage, lost on
   restart — must not run multi-worker. Phase 4 replaces with PostgreSQL users.
4. No security-headers middleware (CSP/HSTS) — relevant only when serving HTML
   from the same origin in production; the API itself is JSON.
5. Seed-admin password previously bypassed policy (D-M5) — fixed Phase 2
   (local-development only path; still env-gated).

## Rules for new code

Env-only secrets; `.env.example` carries placeholders only; DB credentials via
`DATABASE_URL`; no new dependency without evaluation (OWNER_DECISIONS).
