import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:passenger_app/app/app_state.dart';
import 'package:passenger_app/core/config/app_config.dart';
import 'package:passenger_app/core/network/api_client.dart';
import 'package:passenger_app/core/network/api_repository.dart';
import 'package:passenger_app/core/storage/auth_storage.dart';
import 'package:passenger_app/core/storage/preferences_store.dart';

/// Base URL used by every test. No test opens a real socket.
const String testBaseUrl = 'http://127.0.0.1:8000/api/v1';

/// Response bodies captured from the running local backend (see test/fixtures/backend).
String fixtureText(String name) => File('test/fixtures/backend/$name').readAsStringSync();

Object? fixtureJson(String name) => jsonDecode(fixtureText(name));

/// A JSON response with the same content type the backend sends (no charset).
http.Response jsonResponse(Object body, {int status = 200}) => http.Response.bytes(
      utf8.encode(jsonEncode(body)),
      status,
      headers: const {'content-type': 'application/json'},
    );

Map<String, dynamic> okEnvelope(Object? data) => {
      'success': true,
      'message': 'Request completed successfully',
      'data': data,
      'meta': null,
    };

Map<String, dynamic> errorEnvelope(String code, String message, {Object? details}) => {
      'success': false,
      'message': message,
      'error': {'code': code, 'details': details},
    };

/// Secure storage replacement that keeps values in memory.
class FakeAuthStorage extends AuthStorage {
  FakeAuthStorage({String? token, Map<String, dynamic>? user})
      : _token = token,
        _user = user;

  String? _token;
  Map<String, dynamic>? _user;
  int saveCount = 0;
  int clearCount = 0;

  String? get token => _token;

  @override
  Future<void> saveSession(String token, Map<String, dynamic> userJson) async {
    _token = token;
    _user = userJson;
    saveCount++;
  }

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<Map<String, dynamic>?> readUser() async => _user;

  @override
  Future<void> clear() async {
    _token = null;
    _user = null;
    clearCount++;
  }
}

const ApiConfig developmentConfig = ApiConfig(
  environment: AppEnvironment.development,
  baseUrl: testBaseUrl,
  canEditBaseUrl: true,
);

/// Builds an [AppState] wired to [httpClient] and in-memory storage.
Future<AppState> buildAppState({
  required http.Client httpClient,
  FakeAuthStorage? storage,
  ApiConfig config = developmentConfig,
  Duration timeout = const Duration(seconds: 15),
}) async {
  SharedPreferences.setMockInitialValues({'smrt.onboarded': true});
  final prefs = await PreferencesStore.load();
  final auth = storage ?? FakeAuthStorage();
  final api = ApiClient(
    baseUrl: config.baseUrl ?? testBaseUrl,
    httpClient: httpClient,
    storage: auth,
    timeout: timeout,
  );
  return AppState(
    prefs,
    api: api,
    repo: ApiRepository(api),
    authStorage: auth,
    config: config,
  );
}

const Map<String, dynamic> passengerUser = {
  'user_id': 'U-1',
  'email': 'passenger@example.com',
  'full_name': 'Asha Patil',
  'phone': '9876543210',
  'role': 'passenger',
  'status': 'active',
};

http.Response meOk(http.Request request) => jsonResponse(okEnvelope(passengerUser));

http.Response unauthorizedResponse(http.Request request) => jsonResponse(
      errorEnvelope('UNAUTHORIZED', 'Authentication token is invalid.'),
      status: 401,
    );

/// Routes by "METHOD /path"; unknown routes answer 404. Every request is logged.
http.Client routedBackend(
  Map<String, http.Response Function(http.Request request)> routes, {
  List<http.Request>? log,
}) {
  return MockClient((request) async {
    log?.add(request);
    final handler = routes['${request.method} ${request.url.path}'];
    if (handler == null) {
      return jsonResponse(errorEnvelope('RESOURCE_NOT_FOUND', 'No test handler.'), status: 404);
    }
    return handler(request);
  });
}

/// Wraps [child] with the providers the screens expect.
Widget withAppProviders(AppState state, Widget child) {
  return MultiProvider(
    providers: [
      ChangeNotifierProvider<AppState>.value(value: state),
      Provider<ApiRepository>.value(value: state.repo),
    ],
    child: MaterialApp(
      theme: ThemeData(useMaterial3: true),
      home: child,
    ),
  );
}
