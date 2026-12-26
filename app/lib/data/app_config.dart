import 'package:flutter/foundation.dart';

/// Settings given when the app is built, with
/// `--dart-define-from-file=config.json` (see `config.example.json`).
///
/// None of these are passwords, but they differ between test and real use, so
/// they stay out of the code.
abstract final class AppConfig {
  static const apiUrl = String.fromEnvironment('RAAEY_API_URL');
  static const firebaseApiKey = String.fromEnvironment('FIREBASE_API_KEY');
  static const firebaseAppId = String.fromEnvironment('FIREBASE_APP_ID');
  static const firebaseSenderId = String.fromEnvironment('FIREBASE_SENDER_ID');
  static const firebaseProjectId = String.fromEnvironment('FIREBASE_PROJECT_ID');
  static const firebaseAuthDomain = String.fromEnvironment('FIREBASE_AUTH_DOMAIN');

  /// The backend's address, or null to run on sample data.
  static Uri? get backend => apiUrl.isEmpty ? null : checkAddress(apiUrl, release: kReleaseMode);

  /// Refuses an address that would send Mom's data unprotected.
  static Uri checkAddress(String address, {required bool release}) {
    final uri = Uri.parse(address);
    final valid = uri.host.isNotEmpty && (uri.scheme == 'https' || uri.scheme == 'http');
    if (!valid) throw ArgumentError('RAAEY_API_URL is not a web address');
    if (release && uri.scheme != 'https') {
      throw ArgumentError('RAAEY_API_URL must start with https:// in a release build');
    }
    return uri;
  }
}
