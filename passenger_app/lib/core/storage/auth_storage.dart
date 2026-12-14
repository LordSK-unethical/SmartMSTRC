import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Secure persistence for the session token and cached safe profile.
///
/// The password is never stored. The token lives in the platform keystore /
/// keychain via flutter_secure_storage; the (non-sensitive) cached profile
/// is kept alongside it for instant UI restore, then re-validated with
/// GET /auth/me on app start.
class AuthStorage {
  AuthStorage({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const String _tokenKey = 'msrtc.token';
  static const String _userKey = 'msrtc.user';

  final FlutterSecureStorage _storage;

  Future<void> saveSession(String token, Map<String, dynamic> userJson) async {
    await _storage.write(key: _tokenKey, value: token);
    await _storage.write(key: _userKey, value: jsonEncode(userJson));
  }

  Future<String?> readToken() => _storage.read(key: _tokenKey);

  Future<Map<String, dynamic>?> readUser() async {
    final raw = await _storage.read(key: _userKey);
    if (raw == null) return null;
    try {
      return jsonDecode(raw) as Map<String, dynamic>;
    } on FormatException {
      return null;
    }
  }

  Future<void> clear() async {
    await _storage.delete(key: _tokenKey);
    await _storage.delete(key: _userKey);
  }
}
