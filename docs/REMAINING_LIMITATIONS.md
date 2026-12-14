# Remaining Limitations

## External integrations (not built — honest unavailable states instead)
- **Live GPS tracking**: no vehicle feed exists. App shows an unavailable
  state; backend has no position endpoints. Needs GPS hardware/provider + ingest.
- **Payments**: tickets are records with `payment_status="not_integrated"`.
  No payment is taken or simulated. Needs a payment-provider integration.
- **Push notifications**: no FCM/APNs infrastructure; app shows an honest
  empty state. No fabricated alerts.
- **Real seat availability**: occupancy observations exist (conductor-reported,
  labelled observed/estimated) but are not confirmed availability.
- **Official MSRTC booking/timetable systems**: not connected; dataset is
  static observations (2026-12-02/03), operating days unknown.

## Backend
- Token revocation & refresh tokens: stateless JWTs only; logout is
  client-side; password change does not invalidate outstanding tokens (≤30 min).
- No rate limiting on auth endpoints (needs shared-counter design).
- Audit log is log-only (not durable DB records).
- District rollup counts are the dataset's stale snapshot (imported as-is).
- District/division linkage is by recorded text names (dataset-faithful);
  entities renamed in the source need dataset-side fixes.
- Coordinate coverage: 139/8,116 stops (1.7%); geometry derived only
  (7 OSRM + 445 straight-line), no official geometry.
- Multi-leg planner: max 1 transfer, candidate-capped, no timing/walking model.
- Trips/tickets/occupancy: PostgreSQL-only (mock mode returns 503 by design).

## Flutter app
- Android only (no iOS/web projects created); English UI (Marathi-ready structure).
- Verified by analyze + widget/unit tests + debug APK build. Emulator runtime
  verification depends on local emulator availability (see status doc).
- Cleartext HTTP is permitted for dev LAN/emulator hosts — production must
  use HTTPS and remove `usesCleartextTraffic`.
- No conductor/admin Flutter apps yet (backend APIs exist for them).
