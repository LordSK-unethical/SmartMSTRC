import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:passenger_app/core/config/app_config.dart';

ApiConfig resolveWith({
  String env = '',
  String url = '',
  bool release = false,
  bool web = false,
  TargetPlatform platform = TargetPlatform.linux,
  String? saved,
}) {
  return AppConfig.resolve(
    environmentName: env,
    definedBaseUrl: url,
    isReleaseMode: release,
    isWeb: web,
    platform: platform,
    savedDevelopmentBaseUrl: saved,
  );
}

void main() {
  group('development (default)', () {
    test('Android uses the emulator host 10.0.2.2', () {
      final config = resolveWith(platform: TargetPlatform.android);
      expect(config.isValid, isTrue);
      expect(config.environment, AppEnvironment.development);
      expect(config.baseUrl, 'http://10.0.2.2:8000/api/v1');
      expect(config.canEditBaseUrl, isTrue);
    });

    test('web and desktop use 127.0.0.1 and never the emulator address', () {
      final web = resolveWith(web: true, platform: TargetPlatform.android);
      expect(web.baseUrl, 'http://127.0.0.1:8000/api/v1');
      final desktop = resolveWith(platform: TargetPlatform.linux);
      expect(desktop.baseUrl, 'http://127.0.0.1:8000/api/v1');
    });

    test('an explicit API_BASE_URL wins over the platform default', () {
      final config = resolveWith(
        platform: TargetPlatform.android,
        url: 'http://192.168.1.20:8000/api/v1/',
      );
      expect(config.baseUrl, 'http://192.168.1.20:8000/api/v1');
    });

    test('a saved override is used when no build define is given', () {
      final config = resolveWith(saved: 'http://192.168.1.30:8000/api/v1/');
      expect(config.baseUrl, 'http://192.168.1.30:8000/api/v1');
    });

    test('an explicit build define beats the saved override', () {
      final config = resolveWith(
        url: 'http://127.0.0.1:9000/api/v1',
        saved: 'http://192.168.1.30:8000/api/v1',
      );
      expect(config.baseUrl, 'http://127.0.0.1:9000/api/v1');
    });

    test('an unusable saved override is ignored and the default is used', () {
      final config = resolveWith(saved: 'not a url');
      expect(config.baseUrl, 'http://127.0.0.1:8000/api/v1');
    });
  });

  group('explicit environments', () {
    test('staging without API_BASE_URL refuses to start (no local fallback)', () {
      final config = resolveWith(env: 'staging');
      expect(config.isValid, isFalse);
      expect(config.baseUrl, isNull);
      expect(config.error, contains('API_BASE_URL'));
      expect(config.error, contains('never falls back'));
    });

    test('staging requires https', () {
      final config = resolveWith(env: 'staging', url: 'http://staging.example.org/api/v1');
      expect(config.isValid, isFalse);
      expect(config.error, contains('https'));
    });

    test('staging with https is valid, normalized and not editable at runtime', () {
      final config = resolveWith(env: 'staging', url: 'https://api.staging.example.org/api/v1//');
      expect(config.isValid, isTrue);
      expect(config.environment, AppEnvironment.staging);
      expect(config.baseUrl, 'https://api.staging.example.org/api/v1');
      expect(config.canEditBaseUrl, isFalse);
      expect(config.environmentLabel, 'Staging');
    });

    test('production is reserved and never activated', () {
      final config = resolveWith(env: 'production', url: 'https://api.example.org/api/v1');
      expect(config.isValid, isFalse);
      expect(config.error, contains('reserved'));
    });

    test('an unknown environment name is rejected', () {
      final config = resolveWith(env: 'qa');
      expect(config.isValid, isFalse);
      expect(config.error, contains('Unknown APP_ENV'));
    });
  });

  group('release builds', () {
    test('release without APP_ENV is rejected', () {
      final config = resolveWith(release: true);
      expect(config.isValid, isFalse);
      expect(config.error, contains('APP_ENV is not set'));
    });

    test('release development with the default http address is rejected', () {
      final config = resolveWith(env: 'development', release: true, platform: TargetPlatform.android);
      expect(config.isValid, isFalse);
      expect(config.error, contains('https'));
    });

    test('release development with https is valid but not editable at runtime', () {
      final config = resolveWith(
        env: 'development',
        url: 'https://dev-api.example.org/api/v1',
        release: true,
      );
      expect(config.isValid, isTrue);
      expect(config.canEditBaseUrl, isFalse);
    });
  });

  group('validateBaseUrl', () {
    test('rejects relative and hostless values', () {
      expect(AppConfig.validateBaseUrl('/api/v1', requireHttps: false), isNotNull);
      expect(AppConfig.validateBaseUrl('http://', requireHttps: false), isNotNull);
    });

    test('accepts http only when https is not required', () {
      expect(AppConfig.validateBaseUrl('http://10.0.2.2:8000/api/v1', requireHttps: false), isNull);
      expect(AppConfig.validateBaseUrl('http://10.0.2.2:8000/api/v1', requireHttps: true), isNotNull);
      expect(AppConfig.validateBaseUrl('https://example.org/api/v1', requireHttps: true), isNull);
    });
  });
}
