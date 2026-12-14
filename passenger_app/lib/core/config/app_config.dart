import 'package:flutter/foundation.dart';

/// Deployment environments. Selected explicitly with `--dart-define=APP_ENV=...`.
enum AppEnvironment { development, staging, production }

/// The resolved backend configuration, or the reason it cannot be used.
///
/// An invalid configuration is shown to the user instead of silently falling
/// back to another server (see `ConfigErrorApp`).
class ApiConfig {
  const ApiConfig({
    required this.environment,
    this.baseUrl,
    this.error,
    this.canEditBaseUrl = false,
  });

  final AppEnvironment environment;
  final String? baseUrl;
  final String? error;
  final bool canEditBaseUrl;

  bool get isValid => error == null && baseUrl != null;

  String get environmentLabel => switch (environment) {
        AppEnvironment.development => 'Development',
        AppEnvironment.staging => 'Staging',
        AppEnvironment.production => 'Production',
      };
}

/// Resolves the backend address for the current build.
///
/// Compile-time inputs:
/// - `APP_ENV`: `development` (default in debug and profile builds),
///   `staging`, or `production` (reserved; not activated in this build).
///   Release builds must set `APP_ENV` explicitly.
/// - `API_BASE_URL`: absolute URL of the API including `/api/v1`. Required
///   for staging. Release builds require `https://`.
///
/// Development without `API_BASE_URL` uses the Android emulator host
/// (`10.0.2.2`) on Android and `127.0.0.1` elsewhere. A URL saved from the
/// Profile screen overrides that default in development only.
class AppConfig {
  AppConfig._();

  static const String developmentEmulatorUrl = 'http://10.0.2.2:8000/api/v1';
  static const String developmentLocalUrl = 'http://127.0.0.1:8000/api/v1';

  static ApiConfig current({String? savedDevelopmentBaseUrl}) {
    return resolve(
      environmentName: const String.fromEnvironment('APP_ENV'),
      definedBaseUrl: const String.fromEnvironment('API_BASE_URL'),
      isReleaseMode: kReleaseMode,
      isWeb: kIsWeb,
      platform: defaultTargetPlatform,
      savedDevelopmentBaseUrl: savedDevelopmentBaseUrl,
    );
  }

  @visibleForTesting
  static ApiConfig resolve({
    required String environmentName,
    required String definedBaseUrl,
    required bool isReleaseMode,
    required bool isWeb,
    required TargetPlatform platform,
    String? savedDevelopmentBaseUrl,
  }) {
    final name = environmentName.trim();
    if (name.isEmpty && isReleaseMode) {
      return const ApiConfig(
        environment: AppEnvironment.development,
        error: 'APP_ENV is not set. Release builds must name their environment, '
            'for example --dart-define=APP_ENV=staging.',
      );
    }

    final environment = switch (name) {
      '' || 'development' => AppEnvironment.development,
      'staging' => AppEnvironment.staging,
      'production' => AppEnvironment.production,
      _ => null,
    };
    if (environment == null) {
      return ApiConfig(
        environment: AppEnvironment.development,
        error: 'Unknown APP_ENV "$name". Use development or staging.',
      );
    }
    if (environment == AppEnvironment.production) {
      return const ApiConfig(
        environment: AppEnvironment.production,
        error: 'The production environment is reserved and is not activated in this build.',
      );
    }

    final requireHttps = isReleaseMode || environment == AppEnvironment.staging;
    final defined = definedBaseUrl.trim();

    if (environment == AppEnvironment.staging && defined.isEmpty) {
      return const ApiConfig(
        environment: AppEnvironment.staging,
        error: 'Staging needs --dart-define=API_BASE_URL=https://<staging-host>/api/v1. '
            'The app never falls back to a local server.',
      );
    }

    String candidate;
    if (defined.isNotEmpty) {
      candidate = defined;
    } else {
      final saved = savedDevelopmentBaseUrl?.trim() ?? '';
      final savedIsUsable =
          saved.isNotEmpty && validateBaseUrl(saved, requireHttps: requireHttps) == null;
      if (savedIsUsable) {
        candidate = saved;
      } else {
        candidate = (platform == TargetPlatform.android && !isWeb)
            ? developmentEmulatorUrl
            : developmentLocalUrl;
      }
    }

    final error = validateBaseUrl(candidate, requireHttps: requireHttps);
    if (error != null) {
      return ApiConfig(environment: environment, error: error);
    }
    return ApiConfig(
      environment: environment,
      baseUrl: normalize(candidate),
      canEditBaseUrl: environment == AppEnvironment.development && !isReleaseMode,
    );
  }

  /// Returns null when [value] is an acceptable API base URL.
  static String? validateBaseUrl(String value, {required bool requireHttps}) {
    final uri = Uri.tryParse(value.trim());
    if (uri == null || !uri.hasAuthority || uri.host.isEmpty) {
      return 'API_BASE_URL must be an absolute URL such as https://host/api/v1.';
    }
    if (uri.scheme == 'https') return null;
    if (uri.scheme == 'http' && !requireHttps) return null;
    if (requireHttps) return 'This build requires an https:// API_BASE_URL.';
    return 'API_BASE_URL must start with http:// or https://.';
  }

  static String normalize(String value) => value.trim().replaceAll(RegExp(r'/+$'), '');
}
