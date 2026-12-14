# Smart MSRTC — Passenger App (Flutter)

Real Flutter application (Android + Web) for the Smart MSRTC FastAPI backend:
journey planning (direct + one-transfer), routes/stops/services/fares,
ticket records, occupancy lookup, notifications (honest empty state),
profile/auth. Contracts: `../docs/PASSENGER_API_CONTRACT.md`; architecture:
`../docs/FLUTTER_ARCHITECTURE.md`; status: `../docs/FLUTTER_IMPLEMENTATION_STATUS.md`.

## Prerequisites

- Flutter SDK 3.24.5 / Dart 3.5 (developed on this machine from /tmp/opencode/flutter)
- Android SDK 34 + JDK 17 for APK builds; Chrome for web builds/runs
- Backend running (see `../docs/DATABASE_SETUP.md`), e.g.
  `DATA_PROVIDER=postgres DATABASE_URL=… uvicorn app.main:app --port 8000`

## Run

```bash
flutter pub get

# Android emulator (default API URL http://10.0.2.2:8000/api/v1)
flutter run

# Any host / physical device: override the base URL (never hardcode prod localhost)
flutter run --dart-define=API_BASE_URL=http://<host>:8000/api/v1

# Web (dev): serve the backend with CORS for http://localhost:3000 (backend default)
flutter run -d chrome
# or production web build:
flutter build web --release --dart-define=API_BASE_URL=https://<your-api>/api/v1
```

The base URL can also be changed at runtime in Profile → Backend connection
(saved on device). Android manifest allows cleartext HTTP for dev hosts —
production must use HTTPS and remove `usesCleartextTraffic`.

## Verify

```bash
flutter analyze        # clean
flutter test           # 14 tests: api client, models, widgets, theme, navigation, stops
flutter build apk --debug        # Android toolchain required (SDK 34/JDK 17)
flutter build web --release      # web build
```

## Structure (summary)

```
lib/
├── main.dart            # wiring: config → secure storage → ApiClient → AuthController
├── app/                 # MaterialApp + Material 3 light/dark theme tokens
├── core/                # config, errors, network, secure storage
├── shared/              # JSON models + common widgets (loading/error/empty)
└── features/            # shell(5 tabs) · home · journeys · routes · stops · tickets
                         # tracking(unavailable) · occupancy · notifications · auth · profile
```

State: Provider. Business rules (journeys, fares, trips) stay on the backend;
the app labels unknowns honestly — no fabricated positions, alerts, payments,
or seat availability. Auth is the pre-existing real backend session
(secure storage, guest state when signed out); refresh-token lifecycle is a
documented future milestone, not faked here.
