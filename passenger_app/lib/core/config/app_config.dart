import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Runtime API configuration.
///
/// Default base URL points at the Android emulator's view of the dev host
/// (`10.0.2.2`); on a physical device or desktop it can be overridden with
/// `--dart-define=API_BASE_URL=...` or changed at runtime in the Profile
/// screen ("Backend connection"), where it is persisted in local prefs.
/// Never hardcode a production URL here.
class AppConfig {
  AppConfig._();

  static const String _defineUrl = String.fromEnvironment('API_BASE_URL');
  static const String _prefsKey = 'msrtc.apiBase';

  static String get defaultBaseUrl {
    if (_defineUrl.isNotEmpty) return _defineUrl;
    if (defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000/api/v1';
    }
    return 'http://127.0.0.1:8000/api/v1';
  }

  static Future<String> loadBaseUrl() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_prefsKey) ?? defaultBaseUrl;
  }

  static Future<void> saveBaseUrl(String url) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefsKey, url.trim());
  }
}
