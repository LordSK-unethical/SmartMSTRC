import 'package:flutter/material.dart';
import '../core/storage/preferences_store.dart';

/// App-wide UI prototype state. No backend, no network.
class AppState extends ChangeNotifier {
  AppState(this.prefs) {
    _themeMode = prefs.themeMode;
    _locale = prefs.locale;
    _onboarded = prefs.onboarded;
    _recentSearches = prefs.recentSearches;
  }

  final PreferencesStore prefs;

  late ThemeMode _themeMode;
  late Locale _locale;
  late bool _onboarded;
  late List<String> _recentSearches;

  // Prototype auth (local only, no real auth).
  bool _signedInDemo = false;
  DemoProfile _profile = const DemoProfile(
    name: 'Passenger',
    email: 'passenger@example.com',
    phone: '',
  );

  // Notifications local read state.
  final Set<String> _readNotificationIds = {'N2'};

  ThemeMode get themeMode => _themeMode;
  Locale get locale => _locale;
  bool get onboarded => _onboarded;
  List<String> get recentSearches => List.unmodifiable(_recentSearches);
  bool get signedInDemo => _signedInDemo;
  DemoProfile get profile => _profile;

  bool isNotificationRead(String id, bool defaultUnread) {
    if (_readNotificationIds.contains(id)) return true;
    return !defaultUnread;
  }

  void markNotificationRead(String id) {
    _readNotificationIds.add(id);
    notifyListeners();
  }

  void markAllNotificationsRead(Iterable<String> ids) {
    _readNotificationIds.addAll(ids);
    notifyListeners();
  }

  Future<void> setThemeMode(ThemeMode mode) async {
    _themeMode = mode;
    notifyListeners();
    await prefs.setThemeMode(mode);
  }

  Future<void> setLocale(Locale locale) async {
    _locale = locale;
    notifyListeners();
    await prefs.setLocale(locale);
  }

  Future<void> completeOnboarding() async {
    _onboarded = true;
    notifyListeners();
    await prefs.setOnboarded(true);
  }

  Future<void> addRecentSearch(String from, String to) async {
    final entry = '$from → $to';
    _recentSearches = [entry, ..._recentSearches.where((e) => e != entry)].take(6).toList();
    notifyListeners();
    await prefs.saveRecentSearch(from, to);
  }

  Future<void> clearRecentSearches() async {
    _recentSearches = const [];
    notifyListeners();
    await prefs.clearRecentSearches();
  }

  /// Local prototype sign-in: validates locally only, no real auth.
  void signInDemo({required String identifier}) {
    _signedInDemo = true;
    _profile = _profile.copyWith(
      email: identifier.contains('@') ? identifier : _profile.email,
      phone: identifier.contains('@') ? _profile.phone : identifier,
      name: _profile.name.isEmpty ? 'Passenger' : _profile.name,
    );
    notifyListeners();
  }

  void registerDemo({required String name, required String email, required String phone}) {
    _signedInDemo = true;
    _profile = DemoProfile(name: name, email: email, phone: phone);
    notifyListeners();
  }

  void signOutDemo() {
    _signedInDemo = false;
    notifyListeners();
  }

  void updateProfile(DemoProfile profile) {
    _profile = profile;
    notifyListeners();
  }
}

class DemoProfile {
  const DemoProfile({required this.name, required this.email, required this.phone});
  final String name;
  final String email;
  final String phone;

  DemoProfile copyWith({String? name, String? email, String? phone}) => DemoProfile(
        name: name ?? this.name,
        email: email ?? this.email,
        phone: phone ?? this.phone,
      );
}
