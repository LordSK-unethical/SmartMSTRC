import 'package:flutter/foundation.dart';

import '../../core/errors/api_exception.dart';
import '../../core/network/api_client.dart';
import '../../core/storage/auth_storage.dart';
import '../../shared/models/models.dart';

/// Session state for the passenger app.
///
/// The token is stored in secure storage; on startup the cached profile is
/// restored instantly and then re-validated with GET /auth/me (an expired or
/// invalid token clears the session and surfaces a sign-in prompt).
class AuthController extends ChangeNotifier {
  AuthController({required this.api, required this.storage});

  final ApiClient api;
  final AuthStorage storage;

  AppUser? _user;
  bool _busy = false;
  String? _error;

  AppUser? get user => _user;
  bool get isAuthenticated => _user != null;
  bool get busy => _busy;
  String? get error => _error;
  String? get role => _user?.role;

  Future<void> restore() async {
    final cached = await storage.readUser();
    final token = await storage.readToken();
    if (cached != null && token != null) {
      _user = AppUser.fromJson(cached);
      notifyListeners();
      try {
        final me = await api.get('/auth/me', authenticated: true);
        _user = AppUser.fromJson(asMap(me));
        await storage.saveSession(token, _user!.toJson());
      } on ApiException catch (e) {
        if (e.isUnauthorized || e.isForbidden) {
          await _clearSession();
        }
      }
      notifyListeners();
    }
  }

  Future<bool> login(String email, String password) async {
    return _run(() async {
      final data = asMap(await api.post('/auth/login', body: {
        'email': email.trim(),
        'password': password,
      }));
      final token = data['access_token'] as String;
      final user = AppUser.fromJson(asMap(data['user']));
      await storage.saveSession(token, user.toJson());
      _user = user;
    });
  }

  Future<bool> register(String email, String password, String? fullName) async {
    return _run(() async {
      await api.post('/auth/register', body: {
        'email': email.trim(),
        'password': password,
        if (fullName != null && fullName.trim().isNotEmpty)
          'full_name': fullName.trim(),
      });
      // Registration does not log in automatically; sign in explicitly so
      // credential errors surface in one place.
      await login(email, password);
    });
  }

  Future<void> logout() async {
    try {
      await api.post('/auth/logout', body: const {}, authenticated: true);
    } catch (_) {
      // Stateless tokens: the client-side session ends regardless.
    }
    await _clearSession();
    notifyListeners();
  }

  Future<bool> updateProfile({String? fullName, String? phone}) async {
    return _run(() async {
      final data = await api.patch(
        '/auth/me',
        body: {
          if (fullName != null) 'full_name': fullName,
          if (phone != null) 'phone': phone,
        },
        authenticated: true,
      );
      _user = AppUser.fromJson(asMap(data));
      final token = await storage.readToken();
      if (token != null) await storage.saveSession(token, _user!.toJson());
    });
  }

  Future<bool> changePassword(String current, String next) async {
    return _run(() async {
      await api.post(
        '/auth/change-password',
        body: {'current_password': current, 'new_password': next},
        authenticated: true,
      );
    });
  }

  Future<bool> _run(Future<void> Function() action) async {
    _busy = true;
    _error = null;
    notifyListeners();
    try {
      await action();
      return true;
    } on ApiException catch (e) {
      _error = e.userMessage;
      if (e.isUnauthorized) await _clearSession();
      return false;
    } catch (_) {
      _error = 'Something went wrong. Please try again.';
      return false;
    } finally {
      _busy = false;
      notifyListeners();
    }
  }

  Future<void> _clearSession() async {
    _user = null;
    await storage.clear();
  }
}
