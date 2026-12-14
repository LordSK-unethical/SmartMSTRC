import 'dart:async';

import 'package:flutter/material.dart';

import '../core/config/app_config.dart';
import '../core/errors/api_exception.dart';
import '../core/network/api_client.dart';
import '../core/network/api_repository.dart';
import '../core/storage/auth_storage.dart';
import '../core/storage/preferences_store.dart';
import '../shared/models/models.dart';

/// App-wide state: preferences, the passenger session and backend configuration.
///
/// The session token lives only in [AuthStorage]. A 401 from any authenticated
/// call ends the session through [ApiClient.onUnauthorized].
class AppState extends ChangeNotifier {
  AppState(
    this.prefs, {
    required this.api,
    required this.repo,
    required this.authStorage,
    required this.config,
  }) {
    _themeMode = prefs.themeMode;
    _locale = prefs.locale;
    _onboarded = prefs.onboarded;
    _recentSearches = prefs.recentSearches;
    api.onUnauthorized = _expireSession;
  }

  final PreferencesStore prefs;
  final ApiClient api;
  final ApiRepository repo;
  final AuthStorage authStorage;
  final ApiConfig config;

  late ThemeMode _themeMode;
  late Locale _locale;
  late bool _onboarded;
  late List<String> _recentSearches;

  AuthUser? _user;
  bool _sessionReady = false;
  int _ticketsVersion = 0;

  // Local read state for alerts. The backend has no notifications endpoint.
  final Set<String> _readNotificationIds = {'N2'};

  ThemeMode get themeMode => _themeMode;
  Locale get locale => _locale;
  bool get onboarded => _onboarded;
  List<String> get recentSearches => List.unmodifiable(_recentSearches);
  AuthUser? get user => _user;
  bool get signedIn => _user != null;
  bool get sessionReady => _sessionReady;
  String get apiBaseUrl => api.baseUrl;
  String get envLabel => config.environmentLabel;
  bool get canEditBaseUrl => config.canEditBaseUrl;

  /// Bumped whenever the signed-in passenger's ticket records change, so the
  /// Tickets tab (kept alive by the shell) reloads instead of showing stale data.
  int get ticketsVersion => _ticketsVersion;

  void markTicketsChanged() {
    _ticketsVersion++;
    notifyListeners();
  }

  UserProfile get profile => UserProfile(
        name: _user?.fullName?.trim().isNotEmpty == true ? _user!.fullName! : 'Passenger',
        email: _user?.email ?? '',
        phone: _user?.phone ?? '',
      );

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

  /// Restores a stored session. A cached user is shown at once, then the
  /// token is validated with `GET /auth/me`. Only a 401 ends the session; a
  /// network failure keeps the cached user so the app works offline.
  Future<void> restoreSession() async {
    try {
      final token = await authStorage.readToken();
      if (token == null || token.isEmpty) {
        _user = null;
        return;
      }
      final cached = await authStorage.readUser();
      if (cached != null) {
        _user = AuthUser.fromJson(cached);
        notifyListeners();
      }
      try {
        final fresh = await repo.me();
        _user = fresh;
        await authStorage.saveSession(token, fresh.toJson());
      } on ApiException catch (e) {
        if (e.isUnauthorized) {
          _user = null;
          await _clearStoredSession();
        }
      }
    } catch (_) {
      _user = null;
    } finally {
      _sessionReady = true;
      notifyListeners();
    }
  }

  Future<void> signIn({required String email, required String password}) async {
    final session = await repo.login(email: email.trim(), password: password);
    await authStorage.saveSession(session.accessToken, session.user.toJson());
    _user = session.user;
    notifyListeners();
  }

  Future<void> register({
    required String name,
    required String email,
    required String phone,
    required String password,
  }) async {
    await repo.register(
      email: email.trim(),
      password: password,
      fullName: name.trim(),
      phone: phone.trim(),
    );
    await signIn(email: email, password: password);
  }

  Future<void> signOut() async {
    await repo.logout();
    await _clearStoredSession();
    _user = null;
    notifyListeners();
  }

  /// Saves name and phone to the backend account. Email is the account identity
  /// and cannot be changed through the API.
  Future<void> updateProfile(UserProfile profile) async {
    if (_user == null) {
      throw ApiException('Sign in to update your profile.', statusCode: 401);
    }
    final updated = await repo.updateMe(
      fullName: profile.name.trim(),
      phone: profile.phone.trim(),
    );
    final token = await authStorage.readToken();
    if (token != null && token.isNotEmpty) {
      await authStorage.saveSession(token, updated.toJson());
    }
    _user = updated;
    notifyListeners();
  }

  Future<void> changePassword({
    required String currentPassword,
    required String newPassword,
  }) async {
    if (_user == null) {
      throw ApiException('Sign in to change your password.', statusCode: 401);
    }
    await repo.changePassword(currentPassword: currentPassword, newPassword: newPassword);
  }

  /// Applies a new development backend address. Staging and production
  /// addresses come from build defines and cannot be changed at runtime.
  Future<void> setApiBaseUrl(String url) async {
    if (!canEditBaseUrl) {
      throw ApiException('The backend address is set by the build configuration.');
    }
    final error = AppConfig.validateBaseUrl(url, requireHttps: false);
    if (error != null) throw ApiException(error);
    final normalized = AppConfig.normalize(url);
    api.baseUrl = normalized;
    await prefs.setApiBaseUrl(normalized);
    notifyListeners();
  }

  void _expireSession() {
    if (_user == null) return;
    _user = null;
    notifyListeners();
    unawaited(_clearStoredSession());
  }

  Future<void> _clearStoredSession() async {
    try {
      await authStorage.clear();
    } catch (_) {
      // Storage cleanup is best-effort; the in-memory session is already cleared.
    }
  }
}

/// Name, email and phone of the signed-in passenger, as shown and edited in the app.
class UserProfile {
  const UserProfile({required this.name, required this.email, required this.phone});

  final String name;
  final String email;
  final String phone;

  UserProfile copyWith({String? name, String? email, String? phone}) => UserProfile(
        name: name ?? this.name,
        email: email ?? this.email,
        phone: phone ?? this.phone,
      );
}
