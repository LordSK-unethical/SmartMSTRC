import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

class PreferencesStore {
  PreferencesStore(this._prefs);
  final SharedPreferences _prefs;

  static const _themeKey = 'smrt.themeMode';
  static const _localeKey = 'smrt.locale';
  static const _onboardedKey = 'smrt.onboarded';
  static const _recentSearchesKey = 'smrt.recentSearches';
  static const _apiBaseKey = 'smrt.apiBaseUrl';

  static Future<PreferencesStore> load() async {
    final prefs = await SharedPreferences.getInstance();
    return PreferencesStore(prefs);
  }

  ThemeMode get themeMode {
    switch (_prefs.getString(_themeKey)) {
      case 'light':
        return ThemeMode.light;
      case 'dark':
        return ThemeMode.dark;
      default:
        return ThemeMode.system;
    }
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    final value = switch (mode) {
      ThemeMode.light => 'light',
      ThemeMode.dark => 'dark',
      ThemeMode.system => 'system',
    };
    await _prefs.setString(_themeKey, value);
  }

  Locale get locale {
    final code = _prefs.getString(_localeKey);
    if (code == 'mr') return const Locale('mr');
    return const Locale('en');
  }

  Future<void> setLocale(Locale locale) async {
    await _prefs.setString(_localeKey, locale.languageCode);
  }

  bool get onboarded => _prefs.getBool(_onboardedKey) ?? false;
  Future<void> setOnboarded(bool value) => _prefs.setBool(_onboardedKey, value);

  List<String> get recentSearches => _prefs.getStringList(_recentSearchesKey) ?? const [];

  Future<void> saveRecentSearch(String from, String to) async {
    final entry = '$from → $to';
    final next = [entry, ...recentSearches.where((e) => e != entry)].take(6).toList();
    await _prefs.setStringList(_recentSearchesKey, next);
  }

  Future<void> clearRecentSearches() async {
    await _prefs.remove(_recentSearchesKey);
  }

  String? get apiBaseUrl => _prefs.getString(_apiBaseKey);
  Future<void> setApiBaseUrl(String value) => _prefs.setString(_apiBaseKey, value);
}
