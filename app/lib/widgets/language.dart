import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../state/app_state.dart';
import '../theme/raaey_colors.dart';
import '../theme/raaey_theme.dart';
import 'common.dart';

/// A round button with a globe that opens the language menu. For screens
/// without Settings: the parent app, and before signing in.
class LanguageButton extends StatelessWidget {
  const LanguageButton({super.key, this.large = false});

  /// Bigger type in the menu, for the parent app.
  final bool large;

  @override
  Widget build(BuildContext context) => CircleIconButton(
        icon: Icons.language_rounded,
        label: AppStrings.of(context).settingsLanguage,
        onTap: () => chooseLanguage(context, large: large),
      );
}

/// Lets the person pick the language of the app on this phone.
void chooseLanguage(BuildContext context, {bool large = false}) {
  final state = AppScope.read(context);
  showModalBottomSheet<void>(
    context: context,
    backgroundColor: Colors.transparent,
    barrierColor: const Color(0x80081224),
    builder: (sheet) => SafeArea(
      child: Container(
        margin: const EdgeInsets.all(12),
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
        decoration: BoxDecoration(
          color: RaaeyColors.surface,
          borderRadius: BorderRadius.circular(26),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SheetHandle(),
            Padding(
              padding: const EdgeInsets.fromLTRB(8, 10, 8, 8),
              child: Text(
                AppStrings.of(sheet).settingsLanguage,
                style: rx(large ? 24 : 19, weight: FontWeight.w700, color: RaaeyColors.navy),
              ),
            ),
            for (final code in const ['en', 'ar'])
              _LanguageOption(
                large: large,
                // Each language in its own words, so anyone can find theirs.
                name: AppStrings.forLanguage(code).languageName,
                selected: state.locale.languageCode == code,
                onTap: () {
                  Navigator.of(sheet).pop();
                  state.setLocale(Locale(code));
                },
              ),
          ],
        ),
      ),
    ),
  );
}

class _LanguageOption extends StatelessWidget {
  const _LanguageOption({
    required this.large,
    required this.name,
    required this.selected,
    required this.onTap,
  });

  final bool large;
  final String name;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      selected: selected,
      child: Pressable(
        onTap: onTap,
        pressedScale: 0.99,
        child: Container(
          constraints: const BoxConstraints(minHeight: 56),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: selected ? RaaeyColors.emeraldTint : null,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  name,
                  style: rx(large ? 22 : 16, weight: selected ? FontWeight.w600 : FontWeight.w500),
                ),
              ),
              if (selected)
                const Icon(Icons.check_rounded, size: 22, color: RaaeyColors.emeraldText),
            ],
          ),
        ),
      ),
    );
  }
}
