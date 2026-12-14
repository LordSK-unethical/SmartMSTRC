# Flutter Audit (pre-implementation inspection)

Date: 2026-12-15. Baseline executed before changes: `flutter analyze`
clean, `flutter test` **8/8 passed**. Git: branch `master`, clean tree at
`e1b8cda`. Flutter 3.24.5 / Dart 3.5.4; Android SDK 34 + Temurin JDK 17 in
`/tmp/opencode` (SDK relocated to the large disk after tmpfs filled);
PostgreSQL 17 dev instance still running on :5433.

## Existing implementation (reuse, do not overwrite)

`passenger_app/` (Android) already contains a working app from the previous
milestone: Provider state (`AuthController`), `http` ApiClient with envelope
unwrapping, secure-storage sessions, Material 3 light theme, screens for
Home (planner + stop autocomplete), Journey results, Routes + Route detail,
Tickets, Live tracking (honest unavailable), Occupancy, Notifications
(honest empty), Profile, Auth (login/register), and tests
(api_client/models/widget = 8).

## Gaps found against this milestone's brief

1. **No web platform in the repo** — web was previously verified only from a
   scratch copy in /tmp. Fix: add `web/` platform properly; keep Android intact.
2. **No standalone Stops screen** — only a home stop-picker and stops inside
   route detail. Fix: Stops list/search + Stop detail feature.
3. **No dark theme** — light only; `ThemeMode` not wired. Fix: dark scheme + system mode.
4. **Navigation labels/structure** — destinations read Home/Routes/Tickets/
   Alerts/Profile with duplicated AppBars on tab screens. Fix: rename to
   Home/Explore/My Tickets/Notifications/Profile, embed mode without inner AppBar,
   cap content width for wide/web layouts (responsive).
5. **Tests** — no navigation or theme tests. Fix: add both.
6. **Docs** — no FLUTTER_* docs. Fix: architecture, API integration, status.

## Decisions

- **Keep Provider + Navigator + http.** Migrating to Riverpod/GoRouter/Dio
  would rewrite working, tested code for no functional gain at this milestone;
  the brief says adopt them only "if appropriate". Documented in
  FLUTTER_ARCHITECTURE.md; revisit at the auth milestone if routing needs grow.
- **Retain the existing real backend-backed auth** (login/register/profile).
  It is not fake/mock, and §2/§11 require preserving working code. This
  milestone adds *no* new auth features (no OTP, recovery, or refresh-token
  lifecycle); Profile already has a genuine guest state.
- **API gap:** no endpoint lists routes serving a given stop
  (`GET /stops/{id}/routes` does not exist). Stop detail will show full stop
  provenance and state this gap honestly instead of approximating by name search.

## Backend contracts used (verified in code)

`/routes`, `/routes/{id}[/stops|/geometry|/services]`, `/stops`,
`/stops/search`, `/stops/{id}`, `/search`, `/journeys`, `/services`,
`/fares`, `/tickets…`, `/trips/{id}/occupancy/latest`, `/health`.
Full inventory: PASSENGER_API_CONTRACT.md.
