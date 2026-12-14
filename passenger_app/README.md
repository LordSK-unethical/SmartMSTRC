# Smart MSRTC — Passenger App (Flutter)

Real Flutter Android application for the Smart MSRTC FastAPI backend
(journey planning, routes/stops/services/fares, tickets, occupancy,
auth/profile). Design and contracts: `../docs/PASSENGER_API_CONTRACT.md`.

## Prerequisites

- Flutter SDK (developed with 3.24.5 / Dart 3.5.4) — `flutter doctor`
- Android SDK 34 + JDK 17 for APK builds; an Android emulator/device for runtime
- Backend running (see `../docs/DATABASE_SETUP.md`):
  `DATA_PROVIDER=postgres ... uvicorn app.main:app --port 8000`

## Run (development)

```bash
flutter pub get
flutter run                      # emulator: defaults to http://10.0.2.2:8000/api/v1
# physical device / desktop / other host port:
flutter run --dart-define=API_BASE_URL=http://<host>:8000/api/v1
```

The base URL can also be changed at runtime in Profile → Backend connection
(persisted on device). Never ship a hardcoded production localhost URL.

## Verify

```bash
flutter analyze                  # clean
flutter test                     # 8 tests: ApiClient envelope/errors, models, widgets
flutter build apk --debug        # build/app/outputs/flutter-apk/app-debug.apk
```

## Structure

```
lib/
├── main.dart                 # provider wiring + session restore
├── app/                      # MaterialApp + Material 3 theme tokens
├── core/                     # config (base URL), errors, network (ApiClient), secure storage
├── shared/                   # JSON models + common loading/error/empty widgets
└── features/                 # home (planner), journeys, routes, tickets, tracking,
                              # occupancy, notifications, auth, profile, shell
```

State: Provider/ChangeNotifier (AuthController). All business rules stay on
the backend; the app only presents data and labels unknowns honestly
(no fabricated live positions, alerts, payments, or seat availability).
