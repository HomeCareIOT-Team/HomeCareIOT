import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import 'raaey_service.dart';
import 'secret_store.dart';

/// Sends requests to the backend as this phone.
///
/// The caregiver's app has a short-lived access token and a refresh token that
/// changes every time it is used. Mom's phone has one key that lasts until the
/// phone is unlinked.
class ApiClient {
  ApiClient(this.base, this._store, {http.Client? client, this.timeout = const Duration(seconds: 10)})
      : _http = client ?? http.Client();

  final Uri base;
  final Duration timeout;
  final SecretStore _store;
  final http.Client _http;

  static const _refreshKey = 'raaey.refreshToken';
  static const _deviceKey = 'raaey.deviceKey';

  String? _access;
  String? _refresh;
  String? _device;
  Future<void>? _refreshing;

  /// Called once when the backend no longer accepts this phone.
  void Function()? onSignedOut;

  /// Whether this phone has a key or token from before.
  Future<bool> restore() async {
    _refresh = await _store.read(_refreshKey);
    _device = await _store.read(_deviceKey);
    return _refresh != null || _device != null;
  }

  Future<void> useTokens(Map<String, dynamic> tokens) async {
    _access = tokens['access_token'] as String;
    _refresh = tokens['refresh_token'] as String;
    await _store.write(_refreshKey, _refresh!);
  }

  Future<void> useDeviceKey(String key) async {
    _device = key;
    await _store.write(_deviceKey, key);
  }

  Future<void> forget() async {
    _access = _refresh = _device = null;
    await _store.delete(_refreshKey);
    await _store.delete(_deviceKey);
  }

  /// What proves who this phone is, for the live connection.
  Future<String> token() async {
    if (_device != null) return _device!;
    if (_access == null) await refresh();
    return _access!;
  }

  Future<dynamic> get(String path) => _send('GET', path);
  Future<dynamic> post(String path, [Object? body]) => _send('POST', path, body);
  Future<dynamic> put(String path, Object body) => _send('PUT', path, body);
  Future<dynamic> delete(String path) => _send('DELETE', path);
  Future<dynamic> patch(String path, Object body) => _send('PATCH', path, body);

  /// For the requests made before this phone has a token.
  Future<dynamic> postOpen(String path, Object body) async => _read(await _raw('POST', path, body));

  Future<dynamic> _send(String method, String path, [Object? body]) async {
    var token = await this.token();
    var response = await _raw(method, path, body, token);
    if (response.statusCode == 401 && _device == null) {
      // Another request may have refreshed it in the meantime.
      if (_access == token) await refresh();
      token = await this.token();
      response = await _raw(method, path, body, token);
    }
    if (response.statusCode == 401) await _signedOut();
    return _read(response);
  }

  /// Gets a new access token. Only one runs at a time, since the refresh token
  /// changes with every use.
  Future<void> refresh() => _refreshing ??= _doRefresh().whenComplete(() => _refreshing = null);

  Future<void> _doRefresh() async {
    final old = _refresh;
    if (old == null) await _signedOut();
    final response = await _raw('POST', '/auth/refresh', {'refresh_token': old});
    if (response.statusCode == 401) await _signedOut();
    final tokens = _read(response) as Map<String, dynamic>;
    // Signed out while waiting: don't bring the session back.
    if (_refresh != old) throw const ServiceException(ServiceProblem.signedOut);
    await useTokens(tokens);
  }

  Future<Never> _signedOut() async {
    final had = _refresh != null || _device != null;
    await forget();
    if (had) onSignedOut?.call();
    throw const ServiceException(ServiceProblem.signedOut);
  }

  Future<http.Response> _raw(String method, String path, [Object? body, String? token]) async {
    final request = http.Request(method, base.resolve(path));
    if (token != null) request.headers['Authorization'] = 'Bearer $token';
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    try {
      return await _http.send(request).then(http.Response.fromStream).timeout(timeout);
    } on Exception {
      // No internet, no answer in time, or the backend is down.
      throw const ServiceException(ServiceProblem.offline);
    }
  }

  static dynamic _read(http.Response response) {
    final status = response.statusCode;
    try {
      final body = response.bodyBytes.isEmpty ? null : jsonDecode(utf8.decode(response.bodyBytes));
      if (status >= 200 && status < 300) return body;
      final code = ((body as Map<String, dynamic>)['error'] as Map<String, dynamic>)['code'];
      if (code == 'wrong_code') throw const ServiceException(ServiceProblem.wrongCode);
      if (const {404, 409, 422}.contains(status)) {
        throw const ServiceException(ServiceProblem.refused);
      }
    } on ServiceException {
      rethrow;
    } on Object {
      // Not an answer from our backend, e.g. a hotel Wi-Fi sign-in page.
    }
    throw ServiceException(
      status == 429 ? ServiceProblem.tooManyTries : ServiceProblem.failed,
    );
  }

  void close() => _http.close();
}
