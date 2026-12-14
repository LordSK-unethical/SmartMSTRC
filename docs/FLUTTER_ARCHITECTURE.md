# Flutter Architecture

App: `passenger_app/` (Flutter 3.24.5 / Dart 3.5.4, Android + Web platforms).
State: **Provider** (`ChangeNotifier` for session; screens own their async
loading state). Navigation: shell `IndexedStack` + imperative `Navigator`
pushes. HTTP: `http` package behind a single `ApiClient`. JSON: hand-written
`fromJson` models (no codegen — payloads are nullable-heavy; generated models
add build complexity without payoff at this scale).

## Why not Riverpod / GoRouter / Dio (evaluated, deferred)

The previous milestone already shipped this stack working and tested.
Migrating state/routing/HTTP frameworks would rewrite functioning code for
no user-visible gain. Revisit triggers: deep-link requirements beyond
web URL basics, provider-graph complexity in the auth milestone, or
interceptor needs Dio would serve. Decision recorded in FLUTTER_AUDIT.md.

## Directory structure

```
lib/
├── main.dart                  # wiring: config → storage → ApiClient → AuthController(restore)
├── app/
│   ├── app.dart               # MaterialApp (light+dark, ThemeMode.system)
│   └── theme/app_theme.dart   # design tokens: seed palette, spacing, card/input/nav themes
├── core/
│   ├── config/app_config.dart # base URL: --dart-define > saved pref > platform default
│   ├── errors/api_exception.dart
│   ├── network/api_client.dart# envelope unwrap, Bearer injection, timeouts, error mapping
│   └── storage/auth_storage.dart  # flutter_secure_storage token + cached profile
├── shared/
│   ├── models/models.dart     # Stop/Route/Journey/Service/Fare/Ticket/Occupancy/User (+StopDetail)
│   └── widgets/common_widgets.dart  # Loading/Error(+retry)/Empty, UnknownValue, chips
└── features/
    ├── shell/main_shell.dart  # Home · Explore · My Tickets · Notifications · Profile (+760px cap)
    ├── home/home_screen.dart  # planner entry, stop autocomplete, swap, recents, quick grid
    ├── journeys/              # results for GET /journeys (direct + one-transfer cards)
    ├── routes/                # Explore list + route detail (stops/geometry/services/fares)
    ├── stops/                 # stop search/list + stop detail (provenance, gap note)
    ├── tickets/               # own tickets (auth-gated), detail/cancel
    ├── tracking/              # honest unavailable (no GPS feed)
    ├── occupancy/             # latest observation lookup (labelled, never seat availability)
    ├── notifications/         # honest empty state (no push source)
    ├── auth/                  # controller + login/register (pre-existing, real backend)
    └── profile/               # guest state, profile edit, password change, backend connection
```

## Design system

Material 3, seed `#0B5FA5` (transit blue) + amber accent token; light theme
with `#F4F7FA` scaffold, dark theme same seed (`ThemeMode.system`).
4pt spacing scale (`space2/3/4/6`), 14dp cards with hairline borders,
52px minimum filled-button height, filled inputs. Shared states:
`LoadingView`, `ErrorView` (retry), `EmptyView`, `UnknownValue`
("Not recorded" — never a fake placeholder), `DataSourceChip`,
`CoordinateStatusChip` (verified/provisional/quarantined/unavailable).
No official MSRTC branding assets are used or implied.

## Navigation & responsiveness

Shell tabs keep state via `IndexedStack` (tab screens accept `embedded: true`
to drop their own AppBar when pushed instances keep one). Content is
width-capped at 760px and centered — readable on phones, tablets, and web.
Back navigation is standard `Navigator` stack behavior; web builds get
URL-hash routing from Flutter's default web setup.

## Auth readiness (architecture only this milestone)

Guest by default; `AuthController` holds optional session; protected data
(tickets, occupancy lookup) checks `isAuthenticated` and routes to login.
Tokens live in secure storage (never passwords, never plaintext prefs);
`restore()` re-validates via `GET /auth/me` and clears on 401/403.
No OTP/recovery/refresh exists — token expiry (30 min) currently returns the
user to the guest state via the same 401 handling. Refresh-token lifecycle
is designed-for but not implemented (backend has no refresh endpoint).
