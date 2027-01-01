import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../state/presenters.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../utils/formatters.dart';
import '../../widgets/common.dart';
import '../onboarding/caregiver_onboarding.dart';
import 'caregiver_shell.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    final rows = <_SettingRow>[
      _SettingRow(
        icon: Icons.event_repeat_rounded,
        title: s.settingsRoutine,
        value: '${localDigits('${state.routine.length}', s)}${s.routineItemsSuffix}',
        onTap: () => state.go(CareScreen.routine),
      ),
      _SettingRow(
        icon: Icons.language_rounded,
        title: s.settingsLanguage,
        value: s.languageName,
        onTap: () => _chooseLanguage(context),
      ),
      _SettingRow(icon: Icons.groups_rounded, title: s.settingsContacts, value: state.isLive ? state.home?.myName ?? s.onlyYou : s.contactsValue),
      _SettingRow(icon: Icons.bedtime_rounded, title: s.settingsQuiet, value: state.isLive ? s.notSetUp : s.quietValue),
      _SettingRow(
        icon: Icons.smartphone_rounded,
        title: s.settingsMomPhone,
        value: state.isLive ? momPhoneLine(state, s) : s.momPhoneValue,
        connected: !state.isLive || (state.momPhone?.isOnline(state.now()) ?? false),
        onTap: () => _showLinkCode(context),
      ),
      _SettingRow(
        icon: Icons.emergency_rounded,
        title: s.settingsEmergency,
        value: s.emergencyValue,
        onTap: () => state.go(CareScreen.alerts),
      ),
    ];

    return CareScreenScroll(
      padding: const EdgeInsets.fromLTRB(18, 10, 18, 8),
      gap: 18,
      children: [
        BackHeader(
          title: s.settingsTitle,
          backLabel: s.back,
          onBack: () => state.go(CareScreen.home),
        ),
        RaaeyCard(
          radius: 24,
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          child: Column(
            children: [
              for (var i = 0; i < rows.length; i++)
                _SettingTile(row: rows[i], divider: i < rows.length - 1),
            ],
          ),
        ),
        RaaeyCard(
          radius: 24,
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          child: _SettingTile(
            row: _SettingRow(
              icon: Icons.logout_rounded,
              title: s.settingsSignOut,
              value: '',
              onTap: () => _confirmSignOut(context),
            ),
            divider: false,
          ),
        ),
      ],
    );
  }

  /// Shows the code that links Mom's phone again, e.g. for a new phone.
  static void _showLinkCode(BuildContext context) {
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (route) => LinkMomPage(
        onBack: () => Navigator.of(route).pop(),
        onDone: () => Navigator.of(route).pop(),
      ),
    ));
  }

  static void _chooseLanguage(BuildContext context) {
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
                  style: rx(19, weight: FontWeight.w700, color: RaaeyColors.navy),
                ),
              ),
              for (final code in const ['ar', 'en'])
                _LanguageOption(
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

  static void _confirmSignOut(BuildContext context) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: Colors.transparent,
      barrierColor: const Color(0x80081224),
      builder: (sheet) {
        final s = AppStrings.of(sheet);
        return SafeArea(
          child: Container(
            margin: const EdgeInsets.all(12),
            padding: const EdgeInsets.fromLTRB(20, 8, 20, 16),
            decoration: BoxDecoration(
              color: RaaeyColors.surface,
              borderRadius: BorderRadius.circular(26),
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const SheetHandle(),
                const SizedBox(height: 10),
                Text(s.signOutTitle, style: rx(19, weight: FontWeight.w700, color: RaaeyColors.navy)),
                const SizedBox(height: 8),
                Text(s.signOutBody, style: rx(14.5, color: RaaeyColors.inkSecondary, height: 1.6)),
                const SizedBox(height: 20),
                ActionButton(
                  label: s.settingsSignOut,
                  icon: Icons.logout_rounded,
                  background: RaaeyColors.critical,
                  onTap: () {
                    Navigator.of(sheet).pop();
                    AppScope.read(context).signOut();
                  },
                ),
                const SizedBox(height: 8),
                ActionButton(
                  label: s.cancelAction,
                  background: RaaeyColors.surface,
                  foreground: RaaeyColors.navy,
                  borderColor: RaaeyColors.warmBorder,
                  onTap: () => Navigator.of(sheet).pop(),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _LanguageOption extends StatelessWidget {
  const _LanguageOption({required this.name, required this.selected, required this.onTap});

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
                  style: rx(16, weight: selected ? FontWeight.w600 : FontWeight.w500),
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

class _SettingRow {
  const _SettingRow({
    required this.icon,
    required this.title,
    required this.value,
    this.onTap,
    this.connected = false,
  });

  final IconData icon;
  final String title;
  final String value;
  final VoidCallback? onTap;

  /// Shows a green check instead of a chevron (a status, not a link).
  final bool connected;
}

class _SettingTile extends StatelessWidget {
  const _SettingTile({required this.row, required this.divider});

  final _SettingRow row;
  final bool divider;

  @override
  Widget build(BuildContext context) {
    final content = Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 13),
      decoration: BoxDecoration(
        border: divider ? const Border(bottom: BorderSide(color: RaaeyColors.divider)) : null,
      ),
      child: Row(
        children: [
          IconTile(row.icon, size: 42, iconSize: 21),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(row.title, style: rx(14.5, weight: FontWeight.w500)),
                if (row.value.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(row.value, style: rx(12.5, color: RaaeyColors.inkSecondary)),
                ],
              ],
            ),
          ),
          Icon(
            row.connected ? Icons.check_circle_rounded : Icons.chevron_right_rounded,
            size: 21,
            color: row.connected ? RaaeyColors.emerald : RaaeyColors.inkMuted,
          ),
        ],
      ),
    );
    if (row.onTap == null) return MergeSemantics(child: content);
    return Pressable(onTap: row.onTap, pressedScale: 0.99, child: content);
  }
}
