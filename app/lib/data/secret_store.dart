import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Where the phone keeps what proves who it is.
abstract class SecretStore {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

/// The Keychain on iPhone and Keystore encryption on Android.
class PhoneSecretStore implements SecretStore {
  static const _storage = FlutterSecureStorage(
    // Readable after a restart, but never copied to another phone.
    iOptions: IOSOptions(accessibility: KeychainAccessibility.first_unlock_this_device),
  );

  @override
  Future<String?> read(String key) => _storage.read(key: key);

  @override
  Future<void> write(String key, String value) => _storage.write(key: key, value: value);

  @override
  Future<void> delete(String key) => _storage.delete(key: key);
}
