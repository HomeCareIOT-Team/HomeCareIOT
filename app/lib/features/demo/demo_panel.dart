import 'package:flutter/material.dart';

import '../../l10n/app_strings.dart';
import '../../models/care_models.dart';
import '../../state/app_state.dart';
import '../../theme/raaey_colors.dart';
import '../../theme/raaey_theme.dart';
import '../../widgets/common.dart';

/// Small tab on the screen edge that opens the demo controls.
/// Only shown while the app runs on sample data (debug/profile builds).
class DemoButton extends StatelessWidget {
  const DemoButton({super.key, required this.navigatorKey});

  final GlobalKey<NavigatorState> navigatorKey;

  @override
  Widget build(BuildContext context) {
    final s = AppStrings.of(context);
    final height = MediaQuery.sizeOf(context).height;
    return PositionedDirectional(
      end: 0,
      top: height * 0.42,
      child: Material(
        type: MaterialType.transparency,
        child: Pressable(
          semanticLabel: s.demoTitle,
          onTap: () {
            final navContext = navigatorKey.currentContext;
            if (navContext != null) showDemoPanel(navContext);
          },
          child: Container(
            width: 30,
            height: 56,
            alignment: Alignment.center,
            decoration: const BoxDecoration(
              color: Color(0xD913294B),
              borderRadius: BorderRadiusDirectional.horizontal(start: Radius.circular(16)),
              boxShadow: [
                BoxShadow(color: Color(0x40000000), offset: Offset(0, 6), blurRadius: 14),
              ],
            ),
            child: const Icon(Icons.tune_rounded, size: 18, color: Colors.white),
          ),
        ),
      ),
    );
  }
}

Future<void> showDemoPanel(BuildContext context) {
  return showModalBottomSheet<void>(
    context: context,
    backgroundColor: Colors.transparent,
    barrierColor: const Color(0x80081224),
    isScrollControlled: true,
    builder: (_) => const DemoPanel(),
  );
}

class DemoPanel extends StatelessWidget {
  const DemoPanel({super.key});

  void _closeIfOpen(BuildContext context) {
    final route = ModalRoute.of(context);
    if (route != null && route.isCurrent) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final s = AppStrings.of(context);
    return Container(
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(34)),
        boxShadow: RaaeyShadows.sheet,
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(22, 12, 22, 22),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SheetHandle(),
              const SizedBox(height: 16),
              Row(
                children: [
                  const IconTile(Icons.science_rounded, size: 40, radius: 13, iconSize: 21),
                  const SizedBox(width: 12),
                  Flexible(child: Text(s.demoTitle, style: rx(20, weight: FontWeight.w600))),
                ],
              ),
              const SizedBox(height: 18),
              _Segmented(
                options: [
                  (s.demoCaregiver, state.mode == AppMode.caregiver, () => state.setMode(AppMode.caregiver)),
                  (s.demoParent, state.mode == AppMode.parent, () => state.setMode(AppMode.parent)),
                ],
              ),
              const SizedBox(height: 10),
              _Segmented(
                options: [
                  ('عربي', state.isArabic, () => state.setLocale(const Locale('ar'))),
                  ('English', !state.isArabic, () => state.setLocale(const Locale('en'))),
                ],
              ),
              const SizedBox(height: 18),
              ActionButton(
                label: s.demoSimulateFall,
                icon: Icons.bolt_rounded,
                onTap: () {
                  state.simulateFall();
                  _closeIfOpen(context);
                },
                background: RaaeyColors.criticalTint,
                foreground: RaaeyColors.critical,
                height: 52,
                fontSize: 15,
              ),
              const SizedBox(height: 10),
              ActionButton(
                label: s.demoSendReminder,
                icon: Icons.medication_rounded,
                onTap: () {
                  state.sendScheduledReminder();
                  _closeIfOpen(context);
                },
                background: RaaeyColors.emeraldTint,
                foreground: RaaeyColors.emeraldText,
                height: 52,
                fontSize: 15,
              ),
              const SizedBox(height: 6),
              ActionButton(
                label: s.demoReset,
                icon: Icons.restart_alt_rounded,
                onTap: () {
                  state.reset();
                  _closeIfOpen(context);
                },
                background: Colors.transparent,
                foreground: RaaeyColors.inkSecondary,
                height: 44,
                fontSize: 14,
                iconSize: 19,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Segmented extends StatelessWidget {
  const _Segmented({required this.options});

  final List<(String, bool, VoidCallback)> options;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(3),
      decoration: BoxDecoration(
        color: RaaeyColors.appBackground,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: [
          for (final (label, selected, onTap) in options)
            Expanded(
              child: Semantics(
                selected: selected,
                child: Pressable(
                  onTap: onTap,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    height: 44,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: selected ? Colors.white : const Color(0x00FFFFFF),
                      borderRadius: BorderRadius.circular(13),
                      boxShadow: selected ? RaaeyShadows.button : null,
                    ),
                    child: Text(
                      label,
                      style: rx(
                        14,
                        weight: selected ? FontWeight.w600 : FontWeight.w500,
                        color: selected ? RaaeyColors.navy : RaaeyColors.inkSecondary,
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}
