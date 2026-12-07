import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Settings that belong to this phone (not to Mom's account), kept between
/// launches.
abstract final class LocalSettings {
  static const _localeKey = 'raaey.locale';
  static const _signedInKey = 'raaey.signedIn';
  static const _linkedKey = 'raaey.linked';

  /// Whether the caregiver has signed in on this phone.
  static Future<bool> loadSignedIn() => _loadFlag(_signedInKey);
  static Future<void> saveSignedIn(bool value) => _saveFlag(_signedInKey, value);

  /// Whether this phone (Mom's) has been linked to a caregiver.
  static Future<bool> loadLinked() => _loadFlag(_linkedKey);
  static Future<void> saveLinked(bool value) => _saveFlag(_linkedKey, value);

  static Future<bool> _loadFlag(String key) async {
    try {
      return (await SharedPreferences.getInstance()).getBool(key) ?? false;
    } on Object {
      return false;
    }
  }

  static Future<void> _saveFlag(String key, bool value) async {
    try {
      await (await SharedPreferences.getInstance()).setBool(key, value);
    } on Object {
      // Worst case the phone asks to sign in or link again next launch.
    }
  }

  /// The language picked in Settings, or null if it was never changed.
  static Future<Locale?> loadLocale() async {
    try {
      final code = (await SharedPreferences.getInstance()).getString(_localeKey);
      return code == null ? null : Locale(code);
    } on Object {
      return null;
    }
  }

  static Future<void> saveLocale(Locale locale) async {
    try {
      await (await SharedPreferences.getInstance()).setString(_localeKey, locale.languageCode);
    } on Object {
      // Not being able to remember the language is not worth bothering anyone.
    }
  }
}
