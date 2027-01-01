/// Hides the floating reCAPTCHA logo that Google adds to the web version while
/// signing in. The installed apps never show it.
library;

export 'recaptcha_badge_stub.dart' if (dart.library.js_interop) 'recaptcha_badge_web.dart';
