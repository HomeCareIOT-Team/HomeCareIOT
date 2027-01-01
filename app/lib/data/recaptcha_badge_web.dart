import 'package:web/web.dart';

/// Google allows this as long as the page says it uses reCAPTCHA, which
/// `RecaptchaNotice` does.
void hideRecaptchaBadge() {
  const id = 'raaey-recaptcha';
  if (document.getElementById(id) != null) return;
  document.head?.append(
    HTMLStyleElement()
      ..id = id
      ..textContent = '.grecaptcha-badge { visibility: hidden !important; }',
  );
}
