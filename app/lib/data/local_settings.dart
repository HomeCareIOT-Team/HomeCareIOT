import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Settings that belong to this phone (not to Mom's account), kept between
/// launches.
abstract final class LocalSettings {
  static const _localeKey = 'raaey.locale';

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
