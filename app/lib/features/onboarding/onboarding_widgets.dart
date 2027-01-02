import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../l10n/app_strings.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/brand.dart';
import '../../widgets/common.dart';
import '../../widgets/language.dart';

/// Turns Arabic-Indic digits (٠-٩) into 0-9 and drops everything else, so a
/// number or code typed on an Arabic keyboard reads the same.
String digitsOnly(String input) {
  final buffer = StringBuffer();
  for (final rune in input.runes) {
    if (rune >= 0x30 && rune <= 0x39) {
      buffer.writeCharCode(rune);
    } else if (rune >= 0x660 && rune <= 0x669) {
      buffer.writeCharCode(rune - 0x660 + 0x30);
    }
  }
  return buffer.toString();
}

/// An Egyptian mobile number as 10 digits without the leading 0 (e.g.
/// "1012345678"), or null when [input] isn't one.
String? egyptianMobile(String input) {
  var d = digitsOnly(input);
  if (d.startsWith('20') && d.length == 12) d = d.substring(2);
  if (d.startsWith('0')) d = d.substring(1);
  final valid = d.length == 10 && RegExp(r'^1[0125]').hasMatch(d);
  return valid ? d : null;
}

/// "+20 10 1234 5678".
String formatMobile(String tenDigits) =>
    '+20 ${tenDigits.substring(0, 2)} ${tenDigits.substring(2, 6)} ${tenDigits.substring(6)}';

/// Shows [text] (a phone number or code) left to right, one piece of text
/// per group, so the groups never swap places inside Arabic text.
class LtrGroups extends StatelessWidget {
  const LtrGroups(this.text, {super.key, required this.style, this.gap = 8, this.center = false});

  final String text;
  final TextStyle style;
  final double gap;
  final bool center;

  @override
  Widget build(BuildContext context) {
    final groups = text.split(' ');
    return Semantics(
      container: true,
      label: text,
      excludeSemantics: true,
      child: Row(
        textDirection: TextDirection.ltr,
        mainAxisSize: MainAxisSize.min,
        mainAxisAlignment: center ? MainAxisAlignment.center : MainAxisAlignment.start,
        children: [
          for (var i = 0; i < groups.length; i++) ...[
            if (i > 0) SizedBox(width: gap),
            Text(groups[i], style: style, textDirection: TextDirection.ltr),
          ],
        ],
      ),
    );
  }
}

/// Common layout of an onboarding step: logo, title, text, content, and the
/// main button at the bottom.
class OnboardingPage extends StatelessWidget {
  const OnboardingPage({
    super.key,
    required this.title,
    required this.body,
    required this.children,
    required this.primaryLabel,
    required this.onPrimary,
    this.busy = false,
    this.secondary,
    this.onBack,
    this.showLanguage = false,
    this.large = false,
    this.showLogo = true,
  });

  final String title;
  final String body;
  final List<Widget> children;
  final String primaryLabel;

  /// Null disables the main button.
  final VoidCallback? onPrimary;

  /// Shows a spinner in the main button while waiting for an answer.
  final bool busy;
  final Widget? secondary;
  final VoidCallback? onBack;

  /// Lets people change the language before they can reach Settings.
  final bool showLanguage;

  /// Bigger type for Mom's app.
  final bool large;
  final bool showLogo;

  @override
  Widget build(BuildContext context) {
    final scale = large ? 1.2 : 1.0;
    return Scaffold(
      backgroundColor: RaaeyColors.appBackground,
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(24, 12, 24, 16),
                children: [
                  SizedBox(
                    height: 48,
                    child: Row(
                      children: [
                        if (onBack != null)
                          CircleIconButton(
                            // Mirrors itself in Arabic, like the app's other back buttons.
                            icon: Icons.arrow_back_rounded,
                            onTap: onBack!,
                            label: MaterialLocalizations.of(context).backButtonTooltip,
                          ),
                        const Spacer(),
                        if (showLanguage) LanguageButton(large: large),
                      ],
                    ),
                  ),
                  if (showLogo) ...[
                    const SizedBox(height: 8),
                    Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: RaaeyLogo.primary(height: 36 * scale),
                    ),
                    const SizedBox(height: 28),
                  ],
                  Text(
                    title,
                    style: rx(26 * scale, weight: FontWeight.w700, color: RaaeyColors.navy),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    body,
                    style: rx(15.5 * scale, color: RaaeyColors.inkSecondary, height: 1.6),
                  ),
                  const SizedBox(height: 26),
                  ...children,
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  _PrimaryButton(
                    label: primaryLabel,
                    onTap: busy ? null : onPrimary,
                    busy: busy,
                    large: large,
                  ),
                  if (secondary != null) ...[const SizedBox(height: 6), secondary!],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _PrimaryButton extends StatelessWidget {
  const _PrimaryButton({
    required this.label,
    required this.onTap,
    required this.busy,
    required this.large,
  });

  final String label;
  final VoidCallback? onTap;
  final bool busy;
  final bool large;

  @override
  Widget build(BuildContext context) {
    final enabled = onTap != null;
    return Semantics(
      button: true,
      enabled: enabled,
      label: label,
      excludeSemantics: true,
      child: Opacity(
        opacity: enabled || busy ? 1 : 0.45,
        child: ActionButton(
          label: busy ? '' : label,
          onTap: onTap,
          background: RaaeyColors.navy,
          height: large ? 64 : 56,
          fontSize: large ? 18 : 15.5,
          icon: null,
        ),
      ),
    ).withSpinner(busy);
  }
}

extension on Widget {
  Widget withSpinner(bool busy) => busy
      ? Stack(
          alignment: Alignment.center,
          children: [
            this,
            const IgnorePointer(
              child: SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(strokeWidth: 2.5, color: Colors.white),
              ),
            ),
          ],
        )
      : this;
}

/// A quiet text button under the main one ("Change number", "Do it later").
class OnboardingTextButton extends StatelessWidget {
  const OnboardingTextButton({super.key, required this.label, required this.onTap});

  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Pressable(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
        child: Text(
          label,
          textAlign: TextAlign.center,
          style: rx(
            15,
            weight: FontWeight.w600,
            color: onTap == null ? RaaeyColors.inkMuted : RaaeyColors.emeraldText,
          ),
        ),
      ),
    );
  }
}

/// Error text under a field, read out by screen readers when it appears.
class FieldError extends StatelessWidget {
  const FieldError(this.text, {super.key, this.large = false});

  final String? text;
  final bool large;

  @override
  Widget build(BuildContext context) {
    if (text == null) return const SizedBox(height: 22);
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Semantics(
        liveRegion: true,
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(Icons.error_outline_rounded, size: large ? 22 : 18, color: RaaeyColors.critical),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                text!,
                style: rx(large ? 16 : 14, color: RaaeyColors.critical, height: 1.5),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

OutlineInputBorder _border(Color color, double radius) => OutlineInputBorder(
      borderRadius: BorderRadius.circular(radius),
      borderSide: BorderSide(color: color, width: 1.5),
    );

/// Mobile number field with the fixed +20 prefix.
class PhoneField extends StatelessWidget {
  const PhoneField({
    super.key,
    this.autofocus = true,
    this.autofillHints = const [AutofillHints.telephoneNumberNational],
    required this.controller,
    required this.onSubmitted,
    required this.hasError,
    this.onEdited,
  });

  final bool autofocus;
  final List<String> autofillHints;
  final TextEditingController controller;
  final VoidCallback onSubmitted;
  final bool hasError;

  /// Called on every change, e.g. to clear an error that no longer applies.
  final VoidCallback? onEdited;

  @override
  Widget build(BuildContext context) {
    // Phone numbers read left to right in both languages.
    return Directionality(
      textDirection: TextDirection.ltr,
      child: TextField(
        controller: controller,
        autofocus: autofocus,
        keyboardType: TextInputType.phone,
        autofillHints: autofillHints,
        inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9٠-٩ ]')), LengthLimitingTextInputFormatter(14)],
        textInputAction: TextInputAction.done,
        onSubmitted: (_) => onSubmitted(),
        onChanged: (_) => onEdited?.call(),
        style: rx(20, weight: FontWeight.w600, color: RaaeyColors.navy),
        decoration: InputDecoration(
          prefixIcon: Padding(
            padding: const EdgeInsetsDirectional.only(start: 16, end: 8),
            child: Text('+20', style: rx(20, weight: FontWeight.w600, color: RaaeyColors.inkSecondary)),
          ),
          prefixIconConstraints: const BoxConstraints(minWidth: 0, minHeight: 0),
          hintText: '10 1234 5678',
          hintStyle: rx(20, color: RaaeyColors.inkMuted),
          filled: true,
          fillColor: RaaeyColors.inputFill,
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 18),
          enabledBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.warmBorder, 16),
          focusedBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.emerald, 16),
        ),
      ),
    );
  }
}

/// A 6-digit code field: big, spaced digits, filled in from the text message
/// where the phone offers it.
class CodeField extends StatelessWidget {
  const CodeField({
    super.key,
    required this.controller,
    required this.onCompleted,
    required this.hasError,
    this.large = false,
    this.onEdited,
  });

  final TextEditingController controller;
  final VoidCallback onCompleted;
  final bool hasError;
  final bool large;

  /// Called on every change, e.g. to clear an error that no longer applies.
  final VoidCallback? onEdited;

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.ltr,
      child: TextField(
        controller: controller,
        autofocus: true,
        keyboardType: TextInputType.number,
        autofillHints: const [AutofillHints.oneTimeCode],
        textAlign: TextAlign.center,
        inputFormatters: [
          FilteringTextInputFormatter.allow(RegExp(r'[0-9٠-٩]')),
          LengthLimitingTextInputFormatter(6),
        ],
        onChanged: (value) {
          onEdited?.call();
          if (digitsOnly(value).length == 6) onCompleted();
        },
        style: rx(large ? 36 : 30, weight: FontWeight.w700, color: RaaeyColors.navy)
            .copyWith(letterSpacing: large ? 14 : 12),
        decoration: InputDecoration(
          hintText: '••••••',
          hintStyle: rx(large ? 36 : 30, color: RaaeyColors.inkMuted).copyWith(letterSpacing: 12),
          filled: true,
          fillColor: RaaeyColors.inputFill,
          contentPadding: EdgeInsets.symmetric(vertical: large ? 22 : 18),
          enabledBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.warmBorder, 18),
          focusedBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.emerald, 18),
        ),
      ),
    );
  }
}

/// The caregiver's own name.
class NameField extends StatelessWidget {
  const NameField({
    super.key,
    this.autofocus = true,
    this.autofillHints = const [AutofillHints.givenName],
    required this.controller,
    required this.hint,
    required this.onSubmitted,
    required this.onEdited,
    required this.hasError,
  });

  final bool autofocus;
  final List<String> autofillHints;
  final TextEditingController controller;
  final String hint;
  final VoidCallback onSubmitted;
  final VoidCallback onEdited;
  final bool hasError;

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      autofocus: autofocus,
      textCapitalization: TextCapitalization.words,
      autofillHints: autofillHints,
      inputFormatters: [LengthLimitingTextInputFormatter(40)],
      textInputAction: TextInputAction.done,
      onSubmitted: (_) => onSubmitted(),
      onChanged: (_) => onEdited(),
      style: rx(20, weight: FontWeight.w600, color: RaaeyColors.navy),
      decoration: InputDecoration(
        hintText: hint,
        hintStyle: rx(20, color: RaaeyColors.inkMuted),
        filled: true,
        fillColor: RaaeyColors.inputFill,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 18),
        enabledBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.warmBorder, 16),
        focusedBorder: _border(hasError ? RaaeyColors.critical : RaaeyColors.emerald, 16),
      ),
    );
  }
}

/// Says that sign-in on the web uses reCAPTCHA, in place of Google's logo.
class RecaptchaNotice extends StatelessWidget {
  const RecaptchaNotice({super.key});

  Widget _link(String label, String page) => Semantics(
        link: true,
        child: GestureDetector(
          onTap: () => launchUrl(Uri.https('policies.google.com', page)),
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Text(
              label,
              style: rx(12, color: RaaeyColors.inkSecondary)
                  .copyWith(decoration: TextDecoration.underline),
            ),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Wrap(
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 10,
        children: [
          Text(s.recaptchaNotice, style: rx(12, color: RaaeyColors.inkSecondary)),
          _link(s.recaptchaPrivacy, '/privacy'),
          _link(s.recaptchaTerms, '/terms'),
        ],
      ),
    );
  }
}
